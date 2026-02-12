import csv
import io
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


def build_sections_table(hierarchy: Dict[str, Any]) -> str:
    """
    Convert the raw hierarchy produced by `AsanaCollector` into a CSV table
    of sections per project.

    - Each column header is "<team name> | <project name>".
    - Each row under a column is the name of a section belonging to that project.
    - If projects have different numbers of sections, shorter columns are padded
      with empty cells.

    The function returns the CSV content as a string.
    """
    teams = hierarchy.get("teams", []) or []

    # Collect columns as (header, [section names...])
    columns: List[Dict[str, Any]] = []

    for team in teams:
        team_name = team.get("name") or f"Team {team.get('gid', '')}"
        projects = team.get("projects", []) or []

        for project in projects:
            project_name = project.get("name") or f"Project {project.get('gid', '')}"
            header = f"{team_name} | {project_name}"

            sections = project.get("sections", []) or []
            section_names: List[str] = [
                (section.get("name") or f"Section {section.get('gid', '')}")
                for section in sections
            ]

            columns.append({"header": header, "sections": section_names})

    if not columns:
        # No projects / sections, return just an empty string.
        return ""

    headers = [col["header"] for col in columns]
    max_rows = max(len(col["sections"]) for col in columns)

    # Build CSV rows, padding with empty strings where needed.
    rows: List[List[str]] = []
    for row_idx in range(max_rows):
        row: List[str] = []
        for col in columns:
            sections_list: List[str] = col["sections"]
            value = sections_list[row_idx] if row_idx < len(sections_list) else ""
            row.append(value)
        rows.append(row)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    writer.writerows(rows)

    return output.getvalue()


def build_fields_table(hierarchy: Dict[str, Any]) -> str:
    """
    Convert the raw hierarchy produced by `AsanaCollector` into a CSV table
    of custom fields per project.

    - Each column header is "<team name> | <project name>".
    - Each row under a column is the name of a custom field attached
      to that project.
    - If projects have different numbers of fields, shorter columns are padded
      with empty cells.

    The function returns the CSV content as a string.
    """
    teams = hierarchy.get("teams", []) or []

    # Collect columns as (header, [field names...])
    columns: List[Dict[str, Any]] = []

    for team in teams:
        team_name = team.get("name") or f"Team {team.get('gid', '')}"
        projects = team.get("projects", []) or []

        for project in projects:
            project_name = project.get("name") or f"Project {project.get('gid', '')}"
            header = f"{team_name} | {project_name}"

            # `custom_fields` in the collector are the project's custom field settings.
            fields = project.get("custom_fields", []) or []
            field_names: List[str] = [
                (field.get("custom_field", {}).get("name")
                 or field.get("name")
                 or f"Field {field.get('gid', '')}")
                for field in fields
            ]

            columns.append({"header": header, "fields": field_names})

    if not columns:
        return ""

    headers = [col["header"] for col in columns]
    max_rows = max(len(col["fields"]) for col in columns)

    rows: List[List[str]] = []
    for row_idx in range(max_rows):
        row: List[str] = []
        for col in columns:
            fields_list: List[str] = col["fields"]
            value = fields_list[row_idx] if row_idx < len(fields_list) else ""
            row.append(value)
        rows.append(row)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    writer.writerows(rows)

    return output.getvalue()


def build_fields_options(hierarchy: Dict[str, Any]) -> str:
    """
    Convert the raw hierarchy produced by `AsanaCollector` into a CSV table
    of enum options per custom field.

    - Only considers fields whose options have `"resource_type": "enum_option"`.
    - Each column header is "<project name> | <field name>".
    - Each row under a column is the name of an enum option for that field.
    - If fields have different numbers of options, shorter columns are padded
      with empty cells.

    The function returns the CSV content as a string.
    """
    teams = hierarchy.get("teams", []) or []

    # Collect columns as (header, [option names...])
    columns: List[Dict[str, Any]] = []
    seen_headers = set()

    for team in teams:
        team_name = team.get("name") or f"Team {team.get('gid', '')}"
        projects = team.get("projects", []) or []

        for project in projects:
            project_name = project.get("name") or f"Project {project.get('gid', '')}"

            fields = project.get("custom_fields", []) or []
            for field in fields:
                custom_field = field.get("custom_field") or field
                field_name = custom_field.get("name") or f"Field {custom_field.get('gid', '')}"

                # Collect enum options only (resource_type == "enum_option").
                enum_options = custom_field.get("enum_options", []) or []
                option_names: List[str] = [
                    opt.get("name")
                    for opt in enum_options
                    if opt.get("resource_type") == "enum_option" and opt.get("name")
                ]

                if not option_names:
                    continue

                # Include team, project, and field name in the header.
                # Example:
                # "DNR - Vertical Platforms | AJ Vertical - Economy | Local - Content Type"
                header = f"{team_name} | {project_name} | {field_name}"

                # Avoid duplicate columns for the same project+field.
                if header in seen_headers:
                    continue
                seen_headers.add(header)

                columns.append({"header": header, "options": option_names})

    if not columns:
        return ""

    headers = [col["header"] for col in columns]
    max_rows = max(len(col["options"]) for col in columns)

    rows: List[List[str]] = []
    for row_idx in range(max_rows):
        row: List[str] = []
        for col in columns:
            options_list: List[str] = col["options"]
            value = options_list[row_idx] if row_idx < len(options_list) else ""
            row.append(value)
        rows.append(row)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    writer.writerows(rows)

    return output.getvalue()



