from typing import Any, Dict, List


def _make_node(name: str, node_id: str | None = None, children: List[Dict[str, Any]] | None = None) -> Dict[str, Any]:
    """
    Small helper to create a Whimsical-friendly mindmap node.

    Whimsical mindmaps typically expect a nested JSON structure like:
    {
      "name": "Root",
      "children": [
        { "name": "Child 1" },
        { "name": "Child 2", "children": [ ... ] }
      ]
    }
    """
    node: Dict[str, Any] = {"name": name}
    if node_id is not None:
        node["id"] = node_id
    if children:
        node["children"] = children
    return node


def build_projects_hierarchy(hierarchy: Dict[str, Any]) -> Dict[str, Any]:
    """
    Transform the raw hierarchy produced by `AsanaCollector` into a
    nested JSON structure suitable for a Whimsical mindmap.

    Input (from `collector.collect()`):
    {
      "teams": [
        {
          "gid": "...",
          "name": "...",
          "projects": [
            {
              "gid": "...",
              "name": "...",
              "sections": [ { "gid": "...", "name": "..." }, ... ],
              "custom_fields": [ ... ],
            },
            ...
          ],
        },
        ...
      ]
    }

    Output (mindmap-friendly):
    {
      "name": "Asana Projects",
      "children": [
        {
          "name": "<team name>",
          "id": "<team gid>",
          "children": [
            {
              "name": "<project name>",
              "id": "<project gid>",
              "children": [
                { "name": "Section: <section name>", "id": "<section gid>" },
                ...
              ]
            },
            ...
          ]
        },
        ...
      ]
    }
    """
    teams = hierarchy.get("teams", []) or []
    team_nodes: List[Dict[str, Any]] = []

    for team in teams:
        team_name = team.get("name") or f"Team {team.get('gid', '')}"
        team_gid = team.get("gid")

        projects = team.get("projects", []) or []
        project_nodes: List[Dict[str, Any]] = []

        for project in projects:
            project_name = project.get("name") or f"Project {project.get('gid', '')}"
            project_gid = project.get("gid")

            # We only include the team -> project hierarchy.
            # Sections and fields are intentionally omitted.
            project_nodes.append(
                _make_node(
                    name=project_name,
                    node_id=project_gid,
                )
            )

        team_nodes.append(
            _make_node(
                name=team_name,
                node_id=team_gid,
                children=project_nodes,
            )
        )

    return _make_node("Asana Projects", children=team_nodes)


def build_projects_markdown(hierarchy: Dict[str, Any]) -> str:
    """
    Convert the raw hierarchy produced by `AsanaCollector` into an
    indented markdown list of teams and their projects, e.g.:

    # Teams
    - Team Alpha
      - Project A
      - Project B
    - Team Beta
      - Project C
    """
    lines: List[str] = ["# Teams"]

    teams = hierarchy.get("teams", []) or []
    for team in teams:
        team_name = team.get("name") or f"Team {team.get('gid', '')}"
        lines.append(f"- {team_name}")

        projects = team.get("projects", []) or []
        for project in projects:
            project_name = project.get("name") or f"Project {project.get('gid', '')}"
            # Two spaces indent before nested project bullet
            lines.append(f"  - {project_name}")

    return "\n".join(lines)

