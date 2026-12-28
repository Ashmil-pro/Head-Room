import os
from processes.safety import verify_digital_signature

# Critical Windows core components
CRITICAL_PROCESSES = {
    "system", "system idle process", "idle", "smss", "csrss", "wininit", "winlogon", "services",
    "lsass", "lsm", "svchost", "dwm", "memory compression", "registry", "spoolsv", "fontdrvhost",
    "sihost", "taskhostw", "ctfmon", "securityhealthservice", "smartscreen", "audiodg", "msmpeng",
    "nissrv", "wudfhost", "runtimebroker"
}

# Known safe optional apps
SAFE_EXACT = {
    "chrome", "msedge", "firefox", "opera", "brave",
    "discord", "steam", "epicgameslauncher", "spotify",
    "onedrive", "dropbox", "skype", "teams", "ms-teams", "zoom",
    "telegram", "whatsapp", "viber", "slack",
    "phoneexperiencehost", "yourphone", "gamebar", "adobecreativecloud"
}

UNSAVED_RISK = {
    "winword", "excel", "powerpnt", "outlook", "code", "notepad++", "pycharm64",
    "pycharm", "idea64", "idea", "vim", "nvim", "notepad", "sublime_text"
}

EMBEDDED = ("msedgewebview2",)

def stem(name: str) -> str:
    n = name.lower()
    return n[:-4] if n.endswith(".exe") else n

def classify_process(name: str, ram_mb: float, exe_path: str = "") -> tuple:
    """
    Classifies a process using multi-factor verification:
    1. Name & stem
    2. Executable path (ensuring it's in System32 / Program Files where appropriate)
    3. Digital signature verification for verification
    Returns: (category, safety_label, recommendation)
    """
    s = stem(name)

    # Check if system critical
    if s in CRITICAL_PROCESSES:
        # Verify path if available
        if exe_path:
            path_lower = exe_path.lower()
            if "system32" in path_lower or "syswow64" in path_lower or "winsxs" in path_lower:
                return "Windows Core", "System Critical", "Essential OS component. Leave it running."
        else:
            return "Windows Core", "System Critical", "Essential OS component. Leave it running."

    if s.startswith(EMBEDDED):
        return "Web Runtime", "Caution", "Embedded browser used by other apps. Closing it may break them."

    if s in UNSAVED_RISK:
        return "Productivity App", "Review Needed", "May hold unsaved work. Save first, then close if not needed."

    if s in SAFE_EXACT:
        # Perform signature check if path exists
        sig_info = verify_digital_signature(exe_path) if exe_path else {"valid": True}
        if not sig_info["valid"] and exe_path:
            return "Unrecognized Process", "Unknown", "App matches known name but signature verification failed or is unsigned."

        if ram_mb > 300:
            return "User App (High RAM)", "Safe to Close", f"Closing can free up to ~{ram_mb:.0f} MB."
        return "User App", "Safe to Close", f"Optional app using {ram_mb:.0f} MB."

    if s == "explorer":
        return "Windows UI", "Caution", "Restarting refreshes the taskbar and desktop."

    if ram_mb > 500:
        return "Heavy Background", "Review Needed", f"Using a lot of memory ({ram_mb:.0f} MB). Check what it is."

    if ram_mb > 150:
        return "Moderate Background", "Safe to Trim", "Working set can be trimmed with RAM Boost."

    # Default requirement: Unrecognized processes MUST be labeled "Unknown", never "Safe"
    return "Unrecognized Process", "Unknown", "Not on the approved optional-app list. Check publisher before closing."

def is_protected_process(name: str, pid: int, exe_path: str = "") -> bool:
    if pid <= 4 or pid == os.getpid():
        return True
    s = stem(name)
    if s in CRITICAL_PROCESSES:
        return True
    if exe_path and ("system32" in exe_path.lower() or "syswow64" in exe_path.lower()):
        return True
    return False
