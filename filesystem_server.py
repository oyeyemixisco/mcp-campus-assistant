"""Local MCP server exposing a narrow set of filesystem capabilities."""
import argparse
from mcp.server import MCPServer
from workspace_ops import Workspace


def build_server(allow_write=False):
    mcp = MCPServer('Campus Workspace')
    workspace = Workspace()

    @mcp.tool()
    def list_directory() -> list[str]:
        """List available text notes in the workspace."""
        return workspace.list()

    @mcp.tool()
    def read_text_file(name: str) -> str:
        """Read a UTF-8 note by its plain filename, e.g. rag.txt."""
        return workspace.read(name)

    @mcp.tool()
    def read_multiple_files(names: list[str]) -> dict[str, str]:
        """Read up to three named notes. No absolute paths."""
        if not 1 <= len(names) <= 3:
            raise ValueError('Supply one to three filenames.')
        return {name: workspace.read(name) for name in names}

    if allow_write:
        @mcp.tool()
        def write_summary(content: str) -> dict:
            """Create summary.md once. Existing files are never overwritten."""
            return workspace.write_summary(content)
    return mcp

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--approved-write', action='store_true')
    args = parser.parse_args()
    build_server(args.approved_write).run(transport='stdio')
