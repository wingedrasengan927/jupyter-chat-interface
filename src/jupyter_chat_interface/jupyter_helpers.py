from jupyter_server.serverapp import list_running_servers
from pathlib import Path
import requests

def find_jupyter_server(session):
  "A helper function to find the url and token of the active notebook's server"
  kernel_id = session["kernel"]["id"]
  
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

def get_full_nb_path(session):
  nb_name = session["name"]
  return str(Path.cwd() / nb_name)