import asyncio
import json
import pytest
from workspace_ops import Workspace, MAX_BYTES
from agent import run_agent


def test_workspace(tmp_path):
    w=Workspace(tmp_path)
    (tmp_path/'rag.txt').write_text('RAG notes')
    assert w.list()==['rag.txt']
    assert w.read('rag.txt')=='RAG notes'
    for name in ['../rag.txt','/etc/passwd','x\\rag.txt','.env','bad.py']:
        with pytest.raises(ValueError): w.read(name)
    (tmp_path/'large.txt').write_text('x'*(MAX_BYTES+1))
    with pytest.raises(ValueError): w.read('large.txt')


def test_symlinks(tmp_path):
    target=tmp_path/'target.txt'; target.write_text('secret')
    (tmp_path/'link.txt').symlink_to(target)
    (tmp_path/'summary.md').symlink_to(target)
    w=Workspace(tmp_path)
    assert 'link.txt' not in w.list()
    with pytest.raises(ValueError): w.read('link.txt')
    with pytest.raises(ValueError): w.write_summary('test')
    assert target.read_text()=='secret'


def test_write_once(tmp_path):
    w=Workspace(tmp_path)
    assert w.write_summary('approved')['status']=='created'
    with pytest.raises(FileExistsError): w.write_summary('overwrite')
    assert w.read('summary.md')=='approved'


def call(name,args):
    return {'id':'1','type':'function','function':{'name':name,'arguments':json.dumps(args)}}


def test_multi_step_and_draft():
    calls=[]
    replies=iter([{'tool_calls':[call('read',{'name':'rag.txt'})]}, {'tool_calls':[call('propose_summary',{'content':'draft'})]}, {'content':'Ready for review.'}])
    async def execute(name,args):
        calls.append((name,args)); return {'error':False,'data':'note'}
    async def complete(messages,tools):
        return next(replies)
    a=asyncio.run(run_agent('draft summary',[{'function':{'name':'read'}}],execute,complete,allow_draft=True))
    assert a.proposal=='draft' and len(a.trace)==2 and len(calls)==1


def test_forbidden_tool_never_executed():
    replies=iter([{'tool_calls':[call('write_summary',{'content':'bad'})]}, {'content':'Denied'}])
    async def execute(*args): raise AssertionError('Forbidden execution')
    async def complete(*args): return next(replies)
    a=asyncio.run(run_agent('test',[],execute,complete))
    assert a.trace[0]['result']['error'] and a.proposal is None


def test_round_limit():
    async def execute(*args): return {'error':False,'data':'ok'}
    async def complete(*args): return {'tool_calls':[call('read',{})]}
    a=asyncio.run(run_agent('test',[{'function':{'name':'read'}}],execute,complete,max_rounds=2))
    assert len(a.trace)==2 and 'limit' in a.text


def test_call_budget():
    async def execute(*args): raise AssertionError('Exceeded budget')
    async def complete(*args): return {'tool_calls':[call('read',{}),call('read',{})]}
    a=asyncio.run(run_agent('test',[{'function':{'name':'read'}}],execute,complete,max_calls=1))
    assert not a.trace and 'limit' in a.text
