from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("University Assistant")

COURSES = {
    "AI101": {"title": "Generative AI",
              "day": "Monday",
              "deadline": "2026-12-14"},
    "AI202": {"title": "AI Agents and MCP",
              "day": "Friday",
              "deadline": "2026-12-18"},
    "CV101": {"title": "Computer Vision",
              "day": "Tuesday",
              "deadline": "2026-12-15"},
}

def lookup(course_id: str) -> dict:
    key = course_id.strip().upper()
    if key not in COURSES:
        raise ToolError(f"Unknown course: {key}. Use search_courses first.")
    return COURSES[key]

@mcp.tool()
def search_courses(query: str) -> str:
    """Find courses by title or ID. Use an empty query to list all courses."""
    matches = [f"{key}: {value['title']}" for key, value in COURSES.items()
               if query.lower() in f"{key} {value['title']}".lower()]
    return "\n".join(matches) or "No matching courses."

@mcp.tool()
def get_deadline(course_id: str) -> str:
    """Return the assignment deadline for a course ID in YYYY-MM-DD format."""
    return lookup(course_id)["deadline"]

@mcp.tool()
def get_schedule(course_id: str) -> str:
    """Return the weekday on which a course takes place."""
    return lookup(course_id)["day"]

@mcp.tool()
def get_course_details(course_id: str) -> dict:
    """Return the title, weekday and assignment deadline for a course ID."""
    return {"course_id": course_id.strip().upper(), **lookup(course_id)}

@mcp.resource("university://regulations")
def regulations() -> str:
    """Fictional university assignment regulations."""
    return "Submit assignments by 23:59 Paris time on the stated deadline."

@mcp.resource("university://policies")
def policies() -> str:
    """Fictional university policies."""
    return "All students must adhere to the university's code of conduct."

@mcp.prompt()
def study_plan(course_id: str) -> str:
    """Prepare a reusable study-planning request for a course."""
    return f"Retrieve the deadline and schedule for {course_id}, then suggest a study plan."

if __name__ == "__main__":
    mcp.run(transport="stdio")
