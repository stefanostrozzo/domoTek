#!/usr/bin/env python3
"""
Modbus TCP Scanner
Scansione rete locale per dispositivi Modbus TCP (Porta 502)
"""

import socket
import logging
import sys
import os
import time
from dataclasses import dataclass
from typing import List, Optional, Any
from datetime import datetime

# Tenta di importare pymodbus, gestisce l'errore se manca
try:
    from pymodbus.client import ModbusTcpClient
    from pymodbus.exceptions import ModbusException
    PYMODBUS_AVAILABLE = True
except ImportError:
    PYMODBUS_AVAILABLE = False

# Configura il logging (coerente con upnp_scanner)
LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'outputs', 'modbus_scan_debug.log')
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

@dataclass
class ModbusDevice:
    ip: str
    port: int
    unit_id: int
    status: str
    manufacturer: Optional[str] = "Unknown"
    registers_sample: Optional[dict] = None
    error: Optional[str] = None

def get_local_ip():
    """Trova l'indirizzo IP locale per determinare la sottorete"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Non invia dati reali, serve solo a determinare l'interfaccia di uscita
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

def check_port(ip: str, port: int, timeout: float = 0.5) -> bool:
    """Verifica velocemente se la porta 502 è aperta via Socket"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        return result == 0

def probe_modbus(ip: str, port: int) -> Optional[ModbusDevice]:
    """Tenta una connessione Modbus e legge registri di prova"""
    if not PYMODBUS_AVAILABLE:
        logging.error("Libreria 'pymodbus' non trovata. Impossibile scansionare dettagli Modbus.")
        return ModbusDevice(ip, port, 0, "Error", error="Missing pymodbus lib")

    client = ModbusTcpClient(ip, port=port, timeout=2)
    device_data = None
    
    try:
        if client.connect():
            # Tenta di leggere i primi 10 Holding Registers (Standard comune)
            # Unit ID 1 è il default più comune
            rr = client.read_holding_registers(address=0, count=5, slave=1)
            
            regs = {}
            status = "Online"
            err_msg = None
            
            if not rr.isError():
                regs['holding_0_4'] = rr.registers
            else:
                # Se fallisce, prova Input Registers
                rr_input = client.read_input_registers(address=0, count=5, slave=1)
                if not rr_input.isError():
                    regs['input_0_4'] = rr_input.registers
                else:
                    status = "Connection Established (Read Error)"
                    err_msg = str(rr)

            device_data = ModbusDevice(
                ip=ip,
                port=port,
                unit_id=1,
                status=status,
                registers_sample=regs,
                error=err_msg
            )
            logging.info(f"Trovato dispositivo Modbus a {ip}:{port}")
        else:
            logging.debug(f"Connessione rifiutata dal client Modbus su {ip}")

    except Exception as e:
        logging.error(f"Eccezione probing {ip}: {e}")
    finally:
        client.close()

    return device_data

def scan() -> List[ModbusDevice]:
    """Funzione principale chiamata da protocol_handler.py"""
    devices = []
    
    if not PYMODBUS_AVAILABLE:
        print("ERRORE: Libreria 'pymodbus' mancante. Aggiungila a requirements.txt", file=sys.stderr)
        # Ritorna lista vuota per non rompere il loop, ma logga l'errore
        return []

    local_ip = get_local_ip()
    base_ip = ".".join(local_ip.split(".")[:-1]) + "."
    
    logging.info(f"Avvio scansione Modbus su sottorete {base_ip}0/24")
    print(f"Modbus: Scansione sottorete {base_ip}x (Porta 502)... (stderr)", file=sys.stderr)

    # Scansione sequenziale (per semplicità e compatibilità, si potrebbe parallelizzare)
    # Limitiamo il range per demo o scansioniamo tutto 1-254
    for i in range(1, 255):
        target_ip = f"{base_ip}{i}"
        
        # Saltiamo il check su noi stessi se necessario, o includiamolo
        # Check rapido socket prima di caricare pymodbus
        if check_port(target_ip, 502, timeout=0.1):
            print(f"Modbus: Porta aperta trovata su {target_ip}, analisi...", file=sys.stderr)
            device = probe_modbus(target_ip, 502)
            if device:
                devices.append(device)
    
    logging.info(f"Scansione completata. Trovati {len(devices)} dispositivi.")
    return devices

if __name__ == "__main__":
    # Test standalone
    found = scan()
    for d in found:
        print(d)