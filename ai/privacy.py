import os
import json
from typing import List, Dict, Any

class PrivacyFilter:
    @staticmethod
    def sanitize(text: str) -> str:
        """
        Redacts sensitive personal information such as usernames, local paths,
        and machine names before sending system data to Claude API.
        """
        username = os.environ.get("USERNAME", "User")
        userprofile = os.environ.get("USERPROFILE", f"C:\\Users\\{username}")

        # Replace username and profile paths
        sanitized = text.replace(username, "[USERNAME]")
        sanitized = sanitized.replace(userprofile, "[USERPROFILE]")
        sanitized = sanitized.replace(userprofile.lower(), "[USERPROFILE]")

        # Redact common Windows paths containing user folders
        import re
        sanitized = re.sub(r'[A-Za-z]:\\Users\\[^\\]+', r'[USER_PATH]', sanitized, flags=re.IGNORECASE)

        return sanitized

    @classmethod
    def sanitize_snapshot(cls, snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitizes process paths and user fields in snapshot dictionaries."""
        clean_snap = snapshot.copy()
        if "procs" in clean_snap:
            clean_procs = []
            for p in clean_snap["procs"]:
                cp = p.copy()
                if "user" in cp:
                    cp["user"] = "[USER]" if cp["user"] != "-" else "-"
                if "exe_path" in cp:
                    cp["exe_path"] = cls.sanitize(cp["exe_path"])
                clean_procs.append(cp)
            clean_snap["procs"] = clean_procs
        return clean_snap
