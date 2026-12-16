"""Real stdio integration, no API key. Requires MCP SDK v2."""
import asyncio
import pytest
pytest.importorskip('mcp')
from mcp_host import hub, context


def test_two_servers():
    async def check():
        async with hub() as (_,tools,execute):
            assert len(tools)==7
            result=await execute('university__get_deadline',{'course_id':'AI202'})
            assert not result['error'] and '2026-12-18' in str(result)
            result=await execute('university__get_deadline',{'course_id':'UNKNOWN'})
            assert result['error']
            result=await execute('files__read_text_file',{'name':'rag.txt'})
            assert not result['error'] and 'RAG retrieves' in str(result)
            result=await execute('files__read_text_file',{'name':'../.env'})
            assert result['error']
            with pytest.raises(ValueError): await execute('files__write_summary',{'content':'no'})
        assert '23:59' in str(await context('regulations'))
        assert 'AI202' in str(await context('study_plan','AI202'))
    asyncio.run(asyncio.wait_for(check(),timeout=60))
