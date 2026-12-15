from jupyter_server.serverapp import list_running_servers
import ipykernel
import re
from pathlib import Path
import requests
from .nbcli_helpers import nb_connect, nb_read_json

def connect_and_find_notebook_path(active_cell_id):
  kernel_id = re.search('kernel-(.*).json', ipykernel.connect.get_connection_file()).group(1)

  server_details = find_jupyter_server(kernel_id)

  if server_details is None:
    raise ValueError("Jupyter Server Not Found")

  url, token = server_details
  nb_connect(url, token)

  nb_path = find_jupyter_nb_path(kernel_id, url, token, active_cell_id)

  return nb_path
  

def find_jupyter_server(kernel_id):
  "A helper function to find the url and token of the active notebook's server"
  
  all_running_servers = list_running_servers()
  for srv in all_running_servers:
    url = srv["url"]
    token = srv["token"]

    headers = {'Authorization': f"token {token}"}

    # we use a try-catch block here because we may encounter non-existent servers or dead servers
    try:
        response = requests.get(f"{url}api/kernels/{kernel_id}", headers=headers, timeout=2)
    except requests.RequestException:
        continue

    if response.status_code != 200:
      continue

    res_json = response.json()
    if isinstance(res_json, dict):
      res_json = [res_json]

    # a single server may be connected to multiple kernels
    for res in res_json:
      kl_id = res.get("id")
      if kl_id and kl_id == kernel_id:
        return (url, token)
        
  return None

def find_jupyter_nb_path(kernel_id, url, token, active_cell_id):
  headers = {'Authorization': f"token {token}"}
  response = requests.get(f"{url}api/sessions", headers=headers, timeout=2)
  response.raise_for_status()

  sessions = [
    session for session in response.json() if (
      session["type"] == "notebook" and session["kernel"].get("id", "") == kernel_id
      )
  ]

  def nb_contains_active_cell(nb_path):
    content_json = nb_read_json(nb_path)
    all_cell_ids = {cell["id"] for cell in content_json["cells"]}
    return active_cell_id in all_cell_ids

  active_session = [session for session in sessions if nb_contains_active_cell(session["path"])]

  return next(iter(active_session))["path"]

