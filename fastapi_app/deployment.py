"""Read the deployed project's status from the existing Docker inventory and GitHub."""
from datetime import datetime
import json
import logging
from pathlib import Path
import re
from threading import Lock
from time import monotonic
from urllib.request import Request, urlopen

from fastapi import APIRouter
from fastapi.responses import JSONResponse

PROJECT = "led-wall-fastapi-preview"
GITHUB = "https://api.github.com/repos/domu/led-wall-calculator"
BRANCH = "v2"
INVENTORY = Path("/run/docker-inventory/projects.json")
logger = logging.getLogger(__name__)


def github_json(path):
    request = Request(GITHUB + path, headers={"Accept": "application/vnd.github+json"})
    with urlopen(request, timeout=4) as response:
        return json.load(response)


def docker_status():
    try:
        snapshot = json.loads(INVENTORY.read_text())
        project = next(project for project in snapshot["projects"] if project["id"] == PROJECT)
        return [{"service": item["service"], "state": item["state"], "health": item["health"]}
                for item in project["containers"]]
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return None


def deployment_router(release_version):
    router = APIRouter()
    lock = Lock()
    refresh_at = 0
    committed_at = None
    version = None
    declared_version = release_version if re.fullmatch(r"v?\d+\.\d+\.\d+", release_version) else None

    @router.get("/deployment-status", include_in_schema=False)
    def deployment_status():
        nonlocal refresh_at, committed_at, version
        with lock:
            if monotonic() >= refresh_at:
                try:
                    commit = github_json("/commits/" + BRANCH)
                    date = commit["commit"]["committer"]["date"]
                    if datetime.fromisoformat(date.replace("Z", "+00:00")).utcoffset() is None:
                        raise ValueError("Missing timezone in GitHub commit date")
                    committed_at = date
                    if declared_version:
                        releases = github_json("/releases?per_page=100")
                        version = next((release["tag_name"] for release in releases
                                        if release["tag_name"].lstrip("v") == declared_version.lstrip("v")
                                        and not release["draft"] and not release["prerelease"]), None)
                except (OSError, ValueError, KeyError, TypeError) as error:
                    logger.warning("GitHub deployment metadata unavailable: %s", error)
                finally:
                    refresh_at = monotonic() + 300
        return JSONResponse({"containers": docker_status(), "committed_at": committed_at,
                             "branch": BRANCH, "version": version},
                            headers={"Cache-Control": "no-store"})

    return router
