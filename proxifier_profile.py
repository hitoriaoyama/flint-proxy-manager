"""Build a Proxifier profile scoped to one Windows executable."""

import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET


def write_profile(destination, application, host, port):
    path = Path(application)
    # Proxifier interprets separators and glob characters in the Applications field.
    if not path.is_absolute() or path.suffix.lower() != ".exe" or any(c in str(path) for c in ';"*?'):
        raise ValueError("Invalid executable path")

    profile = ET.Element("ProxifierProfile", version="102", platform="Windows",
                         product_id="0", product_minver="400")
    options = ET.SubElement(profile, "Options")
    ET.SubElement(options, "ConnectionLoopDetection", enabled="true", resolve="true")
    ET.SubElement(options, "ProcessOtherUsers", enabled="false")
    ET.SubElement(options, "ProcessServices", enabled="false")
    proxies = ET.SubElement(profile, "ProxyList")
    proxy = ET.SubElement(proxies, "Proxy", id="100", type="SOCKS5")
    ET.SubElement(proxy, "Address").text = host
    ET.SubElement(proxy, "Port").text = str(port)
    ET.SubElement(proxy, "Options").text = "0"
    ET.SubElement(profile, "ChainList")
    rules = ET.SubElement(profile, "RuleList")
    localhost = ET.SubElement(rules, "Rule", enabled="true")
    ET.SubElement(localhost, "Name").text = "Localhost"
    ET.SubElement(localhost, "Targets").text = "localhost; 127.0.0.1; ::1"
    ET.SubElement(localhost, "Action", type="Direct")
    selected = ET.SubElement(rules, "Rule", enabled="true")
    ET.SubElement(selected, "Name").text = "Flint pinned server"
    ET.SubElement(selected, "Applications").text = f'"{path}"'
    ET.SubElement(selected, "Action", type="Proxy").text = "100"
    default = ET.SubElement(rules, "Rule", enabled="true")
    ET.SubElement(default, "Name").text = "Default"
    ET.SubElement(default, "Action", type="Direct")
    ET.indent(profile, space="  ")
    ET.ElementTree(profile).write(destination, encoding="utf-8", xml_declaration=True)

def find_proxifier():
    """Find the official install in Windows' standard program directories."""
    for variable in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"):
        root = os.environ.get(variable)
        if root:
            executable = Path(root) / "Proxifier" / "Proxifier.exe"
            if executable.is_file():
                return executable
    return None


def load_profile(executable, profile_path):
    subprocess.Popen([str(executable), str(profile_path)], cwd=str(executable.parent))
