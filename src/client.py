import os
from typing import Any, Callable, Dict, List, Optional

import asana
from asana.rest import ApiException
from dotenv import load_dotenv


class AsanaClient:
    """
    Thin wrapper around the Asana Python SDK v5.

    - Handles authentication using a personal access token.
    - Exposes simple helpers that just forward to the official SDK.
    - Does not transform or interpret the returned data.
    """

    def __init__(self, access_token: Optional[str] = None) -> None:
        """
        Initialize the Asana client.

        If `access_token` is not provided, this will:
        - Load environment variables from a `.env` file (if present).
        - Read the `ACCESS_TOKEN` environment variable.
        - Read the `ORGANIZATION_GID` environment variable.
        """
        if access_token is None:
            load_dotenv()
            access_token = os.getenv("ACCESS_TOKEN")

        if not access_token:
            raise ValueError(
                "Asana access token is required. "
                "Set ACCESS_TOKEN in your environment or pass it explicitly."
            )

        # Organization GID is required by some v5 endpoints (e.g. TeamsApi.get_teams).
        organization_gid = os.getenv("GID")
        if not organization_gid:
            raise ValueError(
                "Asana organization GID is required. "
                "Set ORGANIZATION_GID in your environment."
            )

        self._organization_gid = organization_gid

        configuration = asana.Configuration()
        configuration.access_token = access_token
        self._api_client = asana.ApiClient(configuration)

        # Expose the raw SDK APIs in case callers need them.
        self.teams_api = asana.TeamsApi(self._api_client)
        self.projects_api = asana.ProjectsApi(self._api_client)
        self.sections_api = asana.SectionsApi(self._api_client)
        self.fields_api = asana.CustomFieldSettingsApi(self._api_client)

    def _paginate(
        self,
        fetch_page: Callable[..., Any],
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """
        Helper that exhausts all pages for list endpoints and returns
        a flat list of items.

        In the Asana Python SDK v5, list endpoints return an iterable /
        generator-like collection that transparently handles `next_page`
        tokens internally, so we just iterate it once and collect items.
        """
        collection = fetch_page(**kwargs)
        return list(collection)

    def get_teams(
        self,
        user_gid: str = "me",
        opts: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """
        Fetch teams for a user within the configured organization.

        Thin wrapper over the v5 method:
        `TeamsApi.get_teams_for_user(user_gid, organization, opts, **kwargs)`

        - `user_gid` defaults to `"me"` (the authenticated user).
        - `organization` is taken from `ORGANIZATION_GID` at init time.
        - `opts` defaults to `{}` but can be overridden per call, e.g.
          `get_teams(user_gid="me", opts={"limit": 100, "opt_fields": "name"})`.
        """
        if opts is None:
            opts = {}

        return self._paginate(
            self.teams_api.get_teams_for_user,
            user_gid=user_gid,
            organization=self._organization_gid,
            opts=opts,
            **kwargs,
        )

    def get_projects(
        self,
        team_gid: str,
        opts: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """
        Fetch all projects for a given team.

        Thin wrapper over:
        `ProjectsApi.get_projects_for_team(team_gid, opts, **kwargs)`

        - `team_gid` is required.
        - `opts` defaults to `{}` but can be overridden per call, e.g.
          `get_projects(team_gid, opts={"limit": 100, "opt_fields": "name"})`.
        """
        if opts is None:
            opts = {}

        return self._paginate(
            self.projects_api.get_projects_for_team,
            team_gid=team_gid,
            opts=opts,
            **kwargs,
        )

    def get_sections(
        self,
        project_gid: str,
        opts: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """
        Fetch all sections for a given project.

        Thin wrapper over:
        `SectionsApi.get_sections_for_project(project_gid, opts, **kwargs)`

        - `project_gid` is required.
        - `opts` defaults to `{}` but can be overridden per call, e.g.
          `get_sections(project_gid, opts={"limit": 100, "opt_fields": "name"})`.
        """
        if opts is None:
            opts = {}

        return self._paginate(
            self.sections_api.get_sections_for_project,
            project_gid=project_gid,
            opts=opts,
            **kwargs,
        )

    def get_custom_fields(
        self,
        project_gid: str,
        opts: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """
        Fetch custom field settings for a given project.

        Note: The Asana API models this as "custom field settings" on a project.
        This method simply forwards to:
        `ProjectsApi.get_custom_field_settings_for_project(project_gid, **kwargs)`
        and returns the raw response.
        """
        if opts is None:
            opts = {}
        
        return self._paginate(
            self.fields_api.get_custom_field_settings_for_project,
            project_gid=project_gid,
            opts=opts,
            **kwargs,
        )

