from typing import Any, Dict, List

from client import AsanaClient

import logging

logger = logging.getLogger(__name__)

class AsanaCollector:
    """
    Orchestrates calls to Asana to build an in-memory representation
    of the workspace hierarchy:

    teams -> projects -> sections + custom fields.
    """

    def __init__(self, client: AsanaClient | None = None) -> None:
        # Allow passing a preconfigured client (for tests), or create a default one.
        self.client = client or AsanaClient()

    def collect(self) -> Dict[str, Any]:
        """
        Build and return a nested dictionary of:

        {
          "teams": [
            {
              ...team fields...,
              "projects": [
                {
                  ...project fields...,
                  "sections": [ { ...section... }, ... ],
                  "custom_fields": [ { ...custom field setting... }, ... ],
                },
                ...
              ],
            },
            ...
          ]
        }
        """
        hierarchy: Dict[str, Any] = {"teams": []}

        teams = self.client.get_teams()
        for team in teams:
            team_entry: Dict[str, Any] = dict(team)
            team_entry["projects"] = []

            team_gid = team.get("gid")
            print("Collecting projects for team: {}".format(team.get("name", team_gid)))
            if not team_gid:
                hierarchy["teams"].append(team_entry)
                continue

            projects = self.client.get_projects(team_gid=team_gid)
            for project in projects:
                project_entry: Dict[str, Any] = dict(project)

                project_gid = project.get("gid")
                if not project_gid:
                    project_entry["sections"] = []
                    project_entry["custom_fields"] = []
                    team_entry["projects"].append(project_entry)
                    continue

                sections = self.client.get_sections(project_gid=project_gid)
                custom_fields = self.client.get_custom_fields(project_gid=project_gid)

                project_entry["sections"] = sections
                project_entry["custom_fields"] = custom_fields

                team_entry["projects"].append(project_entry)

            hierarchy["teams"].append(team_entry)

        return hierarchy