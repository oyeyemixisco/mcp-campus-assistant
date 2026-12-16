"""MCP connections, capability discovery and routing. No direct server imports."""
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
import sys
import os

BASE = Path(__file__).resolve().parent
ALLOW = {'university':{'search_courses','get_deadline','get_schedule','get_course_details'}, 'files':{'list_directory','read_text_file','read_multiple_files'}}

@asynccontextmanager
async def connect(script, *args):
    from mcp import Client, StdioServerParameters
    from mcp.client.stdio import stdio_client
    # Do not deliberately forward API credentials to child processes.
    env = {k:v for k,v in os.environ.items() if k in {'PATH','HOME','USERPROFILE','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LC_ALL','PYTHONUTF8'}}
    params = StdioServerParameters(command=sys.executable,args=[str(BASE / script),*args],env=env)
    async with Client(stdio_client(params), mode='auto') as client:
        yield client


def packed(result):
    return {'error':bool(result.is_error),'data':result.model_dump(mode='json',by_alias=True)}

@asynccontextmanager
async def hub():
    async with AsyncExitStack() as stack:
        clients = {key:await stack.enter_async_context(connect(script)) for key,script in [('university','university_server.py'),('files','filesystem_server.py')]}
        tools, routes = [], {}
        for key, client in clients.items():
            for t in (await client.list_tools()).tools:
                if t.name not in ALLOW[key]:
                    continue
                name = key + '__' + t.name
                routes[name] = (client,t.name)
                tools.append({'type':'function','function':{'name':name,'description':t.description or '', 'parameters':t.input_schema}})
        async def execute(name,args):
            if name not in routes:
                raise ValueError('Unknown or forbidden tool.')
            client, original = routes[name]
            return packed(await client.call_tool(original,args))
        yield clients,tools,execute

async def inspect():
    async with hub() as (clients,tools,_):
        u=clients['university']
        return {'tools':tools,'resources':(await u.list_resources()).model_dump(mode='json'),'prompts':(await u.list_prompts()).model_dump(mode='json')}

async def context(kind, course='AI202'):
    async with connect('university_server.py') as client:
        if kind in {'regulations','policies'}:
            result=await client.read_resource('university://'+kind)
        elif kind=='study_plan':
            result=await client.get_prompt('study_plan',{'course_id':course})
        else:
            raise ValueError('Unknown context.')
        return result.model_dump(mode='json')

async def save_approved(content):
    async with connect('filesystem_server.py','--approved-write') as client:
        return packed(await client.call_tool('write_summary',{'content':content}))

async def ask(question,key,model,history=(),allow_draft=False):
    from agent import groq_answer
    async with hub() as (_,tools,execute):
        return await groq_answer(question,tools,execute,key,model,history,allow_draft)

async def demo(workflow):
    """Fixed, transparent workflows using real MCP calls, without an LLM."""
    from agent import Answer
    trace=[]
    async with hub() as (_,tools,execute):
        if workflow=='Course lookup':
            steps=[('university__search_courses',{'query':'MCP'}),('university__get_course_details',{'course_id':'AI202'})]
        else:
            steps=[('files__list_directory',{}),('files__read_multiple_files',{'names':['rag.txt','mcp.txt','agents.txt']})]
        for name,args in steps:
            result=await execute(name,args)
            trace.append({'tool':name,'arguments':args,'result':result})
    # Render actual tool payloads, never hard-code the returned facts.
    import json
    last=trace[-1]['result']
    return Answer('MCP returned the following data:\n\n```json\n'+json.dumps(last['data'],indent=2,ensure_ascii=False)+'\n```',trace)
