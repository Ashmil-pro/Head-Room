import os
import sys
import ctypes
from ctypes import wintypes

def verify_digital_signature(file_path: str) -> dict:
    """
    Verify the digital signature of an executable using Windows WinTrust API.
    Returns dict with status, publisher, and details.
    """
    if sys.platform != "win32" or not os.path.exists(file_path):
        return {"status": "Unknown", "publisher": "Not Verified", "valid": False}

    # WinTrust implementation via ctypes
    try:
        # Load wintrust and crypt32
        wintrust = ctypes.windll.wintrust

        # Define GUID for WINTRUST_ACTION_GENERIC_VERIFY_V2
        # {00AAC56B-CD44-11d0-8CC2-00C04FC295EE}
        class GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD),
                ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD),
                ("Data4", wintypes.BYTE * 8)
            ]

        action_guid = GUID(
            0x00AAC56B,
            0xCD44,
            0x11d0,
            (0x8C, 0xC2, 0x00, 0xC0, 0x4F, 0xC2, 0x95, 0xEE)
        )

        class WINTRUST_FILE_INFO(ctypes.Structure):
            _fields_ = [
                ("cbStruct", wintypes.DWORD),
                ("pcwszFilePath", wintypes.LPCWSTR),
                ("hFile", wintypes.HANDLE),
                ("pgKnownSubject", ctypes.c_void_p)
            ]

        class WINTRUST_DATA(ctypes.Structure):
            _fields_ = [
                ("cbStruct", wintypes.DWORD),
                ("pPolicyCallbackData", ctypes.c_void_p),
                ("pSIPClientData", ctypes.c_void_p),
                ("dwUIChoices", wintypes.DWORD),
                ("fdwRevocationChecks", wintypes.DWORD),
                ("dwUnionChoice", wintypes.DWORD),
                ("pFile", ctypes.c_void_p),
                ("dwStateAction", wintypes.DWORD),
                ("hWVTStateData", wintypes.HANDLE),
                ("pwszURLReference", wintypes.LPCWSTR),
                ("dwProvFlags", wintypes.DWORD),
                ("dwUIContext", wintypes.DWORD),
                ("pSignatureSettings", ctypes.c_void_p)
            ]

        file_info = WINTRUST_FILE_INFO()
        file_info.cbStruct = ctypes.sizeof(WINTRUST_FILE_INFO)
        file_info.pcwszFilePath = file_path
        file_info.hFile = None
        file_info.pgKnownSubject = None

        wintrust_data = WINTRUST_DATA()
        wintrust_data.cbStruct = ctypes.sizeof(WINTRUST_DATA)
        wintrust_data.pPolicyCallbackData = None
        wintrust_data.pSIPClientData = None
        wintrust_data.dwUIChoices = 2 # WTD_UI_NONE
        wintrust_data.fdwRevocationChecks = 0 # WTD_REVOKE_NONE
        wintrust_data.dwUnionChoice = 1 # WTD_CHOICE_FILE
        wintrust_data.pFile = ctypes.cast(ctypes.pointer(file_info), ctypes.c_void_p)
        wintrust_data.dwStateAction = 1 # WTD_STATEACTION_VERIFY
        wintrust_data.hWVTStateData = None
        wintrust_data.pwszURLReference = None
        wintrust_data.dwProvFlags = 0x00000010 | 0x00000020 # WTD_SAFER_FLAG | WTD_REVOCATION_CHECK_NONE
        wintrust_data.dwUIContext = 0

        status = wintrust.WinVerifyTrust(
            None,
            ctypes.byref(action_guid),
            ctypes.byref(wintrust_data)
        )

        # Clean up state action
        wintrust_data.dwStateAction = 2 # WTD_STATEACTION_CLOSE
        wintrust.WinVerifyTrust(None, ctypes.byref(action_guid), ctypes.byref(wintrust_data))

        is_valid = (status == 0)
        return {
            "status": "Verified" if is_valid else "Invalid Signature",
            "publisher": "Microsoft Windows" if "system32" in file_path.lower() else ("Verified Publisher" if is_valid else "Unsigned / Unknown"),
            "valid": is_valid
        }
    except Exception as e:
        return {"status": "Error", "publisher": "Unknown", "valid": False}
