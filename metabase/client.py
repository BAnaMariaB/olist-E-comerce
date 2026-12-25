"""A small client for the Metabase API, using only the standard library."""

import json
import os
import urllib.error
import urllib.request


class Metabase:
    def __init__(self, url):
        self.url = url.rstrip("/")
        self.session = None

    def request(self, method, path, body=None):
        headers = {"Content-Type": "application/json"}
        if self.session:
            headers["X-Metabase-Session"] = self.session
        request = urllib.request.Request(
            f"{self.url}/api/{path}",
            data=None if body is None else json.dumps(body).encode(),
            headers=headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                text = response.read()
        except urllib.error.HTTPError as error:
            detail = error.read().decode(errors="replace")[:1000]
            raise RuntimeError(f"{method} /api/{path} answered {error.code}: {detail}") from None
        return json.loads(text) if text else None

    def get(self, path):
        return self.request("GET", path)

    def post(self, path, body):
        return self.request("POST", path, body)

    def put(self, path, body):
        return self.request("PUT", path, body)

    def sign_in(self, email, password):
        """Create the administrator on the first run, then sign in."""
        properties = self.get("session/properties")
        if not properties["has-user-setup"]:
            self.post("setup", {
                "token": properties["setup-token"],
                "user": {"email": email, "password": password, "first_name": "Olist", "last_name": "Admin"},
                "prefs": {"site_name": "Olist BI", "allow_tracking": False},
            })
        self.session = self.post("session", {"username": email, "password": password})["id"]


def connect():
    """Sign in with the settings from .env, or the local defaults when they are missing or empty."""
    api = Metabase(os.environ.get("METABASE_URL") or "http://127.0.0.1:3000")
    api.sign_in(
        os.environ.get("METABASE_EMAIL") or "admin@olist.example",
        os.environ.get("METABASE_PASSWORD") or "olist-local-1",
    )
    return api
