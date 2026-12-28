import os
from typing import List, Dict, Any
try:
    import anthropic
except ImportError:
    anthropic = None

from ai.privacy import PrivacyFilter

class ClaudeAssistant:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        self.client = anthropic.Anthropic(api_key=self.api_key) if (anthropic and self.api_key) else None

    def analyze_system(self, snapshot: Dict[str, Any]) -> str:
        if not self.client:
            return "Anthropic API key not configured. Set ANTHROPIC_API_KEY environment variable to enable AI diagnostics."

        safe_snap = PrivacyFilter.sanitize_snapshot(snapshot)

        prompt = f"""
You are an expert Windows System Administrator and Performance Analyst.
Analyze the following system snapshot and provide clear, actionable insights, highlighting any resource bottlenecks, suspicious unrecognized processes, or memory issues:

System Metrics:
- CPU Usage: {safe_snap.get('cpu', 0):.1f}%
- RAM Usage: {safe_snap.get('ram', 0):.1f}% ({safe_snap.get('ram_used', 0):.0f} MB / {safe_snap.get('ram_total', 0):.0f} MB)
- Top 5 Processes by RAM:
"""
        top_procs = sorted(safe_snap.get("procs", []), key=lambda x: -x.get("ram_mb", 0))[:5]
        for p in top_procs:
            prompt += f"  - {p.get('name')}: {p.get('ram_mb', 0):.1f} MB RAM, {p.get('cpu_pct', 0):.1f}% CPU, Category: {p.get('category')}, Safety: {p.get('safety')}\n"

        prompt += "\nProvide a concise analysis with bullet points and recommended actions."

        try:
            message = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            return message.content[0].text
        except Exception as e:
            return f"Failed to communicate with Claude API: {e}"

    def chat(self, history: List[Dict[str, str]], user_message: str) -> str:
        if not self.client:
            return "Anthropic API key not configured."

        sanitized_msg = PrivacyFilter.sanitize(user_message)
        messages = history + [{"role": "user", "content": sanitized_msg}]

        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=800,
                messages=messages
            )
            return response.content[0].text
        except Exception as e:
            return f"Error: {e}"
