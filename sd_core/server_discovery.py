
from typing import Optional
import psutil


def _get_pids_by_name(process_name: str) -> dict:

    while True:
        for process in psutil.process_iter(['pid', 'name', 'status']):
            if process.info['name'].lower() == process_name.lower() and process.info['status'] == psutil.STATUS_RUNNING:
                
                pid = process.info['pid']
                process = psutil.Process(pid)
                for conn in process.net_connections(kind="inet"):
                    if conn.laddr:
                        process_data = {
                            'pid': process.pid,
                            'name': process.name(),
                            'host': conn.laddr.ip,
                            'port': conn.laddr.port,
                            'status': conn.status,
                            'is_process_running': process.is_running()
                        }
                        if process_data['status'].lower() == 'listen':
                            return process_data
        return None

def get_active_server_url(process_name: str = "sd-server", host: str = "127.0.0.1") -> Optional[str]:

    process_data = _get_pids_by_name(process_name)
    if process_data is None:
        return None

    host = process_data['host']
    port = process_data['port']

    return f"http://{host}:{port}"


if __name__ == '__main__':

    test = get_active_server_url(process_name='python3.11')
    print(test)
