"""Streamlit interface. Run locally: streamlit run app.py."""
import asyncio
import json
import os
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from mcp_host import ask, demo, inspect, context, save_approved

load_dotenv(Path(__file__).with_name('.env'))
st.set_page_config(page_title='University MCP Assistant for Students',page_icon='🎓',layout='wide')
st.title('University MCP Assistant for Students')
st.caption('Mini Course information · Knowledge retrieval · Human-in-loop Approval · Reproducible workflows')
st.info('Fictional university data. Local MCP servers. In AI Agent mode, questions and returned file contents are sent to Groq; use non-sensitive notes to test.')
for key,value in {'history':[],'trace':[],'proposal':None,'catalog':None}.items():
    if key not in st.session_state:
        st.session_state[key]=value


def run(coro):
    return asyncio.run(asyncio.wait_for(coro,timeout=240))


def show_trace(trace):
    if not trace:
        return
    errors=sum(bool(t['result']['error']) for t in trace)
    a,b,c=st.columns(3)
    a.metric('Tool steps',len(trace)); b.metric('Successful',len(trace)-errors); c.metric('Errors',errors)
    for i,t in enumerate(trace,1):
        with st.expander(f"{i}. {'Error' if t['result']['error'] else 'OK'} · {t['tool']}"):
            st.write('Arguments'); st.json(t['arguments'] or {})
            st.write('Result'); st.json(t['result'])
    st.download_button('Download tool trace',json.dumps(trace,indent=2,ensure_ascii=False),file_name='tool_trace.json',mime='application/json',key='trace_download')

with st.sidebar:
    st.header('Settings')
    mode=st.radio('Mode',['AI agent','MCP demo (no API key)'])
    key=st.text_input('Groq API key',type='password',placeholder='Uses .env if blank') or os.getenv('GROQ_API_KEY','')
    model=st.text_input('Model',value=os.getenv('GROQ_MODEL','openai/gpt-oss-20b'))
    allow=st.checkbox('Allow summary drafts',value=True)
    st.caption('The model cannot write files. Saving a draft requires a separate approval.')
    if st.button('Clear conversation'):
        st.session_state.history=[]; st.session_state.trace=[]; st.session_state.proposal=None
        st.rerun()
    st.markdown('**Example questions**\n\n- Which course covers MCP and when is its deadline?\n- Compare RAG, MCP and AI agents using the notes.\n- Read the notes and draft a study summary.')

chat, capabilities, review=st.tabs(['Assistant','MCP inspector','Review & save'])
with chat:
    left,right=st.columns([3,2])
    with left:
        if mode=='MCP demo (no API key)':
            st.caption('Fixed workflows, not LLM decisions. Calls the actual MCP servers.')
            workflow=st.selectbox('Workflow',['Course lookup','Read course notes'])
            if st.button('Run demo'):
                try:
                    with st.spinner('Calling MCP servers…'):
                        result=run(demo(workflow))
                    st.session_state.history += [{'role':'user','content':workflow},{'role':'assistant','content':result.text}]
                    st.session_state.trace=result.trace
                except Exception as exc:
                    st.error(f'MCP demo failed: {type(exc).__name__}. Check dependencies and terminal output.')
        for msg in st.session_state.history:
            with st.chat_message(msg['role']):
                st.markdown(msg['content'])
        if mode=='AI agent':
            with st.form('ask_form',clear_on_submit=True):
                question=st.text_area('Ask about courses or notes',max_chars=4000)
                submitted=st.form_submit_button('Send',disabled=not bool(key))
            if not key:
                st.warning('Set GROQ_API_KEY or select MCP demo mode.')
            if submitted and question.strip():
                try:
                    with st.spinner('Discovering tools and answering…'):
                        result=run(ask(question,key,model,st.session_state.history,allow))
                    st.session_state.history += [{'role':'user','content':question},{'role':'assistant','content':result.text}]
                    st.session_state.history=st.session_state.history[-16:]
                    st.session_state.trace=result.trace
                    st.session_state.proposal=result.proposal
                    st.rerun()
                except Exception as exc:
                    st.error(f'Request failed: {type(exc).__name__}. Check API key, model, connection and installed SDK.')
    with right:
        st.subheader('Latest tool activity')
        show_trace(st.session_state.trace)
        if st.session_state.proposal:
            st.info('A draft is ready in Review & save.')
with capabilities:
    if st.button('Discover MCP capabilities'):
        try:
            st.session_state.catalog=run(inspect())
        except Exception as exc:
            st.error(f'Discovery failed: {type(exc).__name__}')
    if st.session_state.catalog:
        for name,value in st.session_state.catalog.items():
            st.subheader(name.title()); st.json(value)
    st.subheader('Resources and prompts')
    kind=st.selectbox('Read or render',['regulations','policies','study_plan'])
    course=st.selectbox('Course ID',['AI101','AI202','CV101'])
    if st.button('Fetch MCP context'):
        try:
            st.json(run(context(kind,course)))
        except Exception as exc:
            st.error(f'Request failed: {type(exc).__name__}')
with review:
    st.subheader('Summary approval')
    st.caption('Saving creates workspace/summary.md through MCP. Existing summaries are never overwritten.')
    if st.session_state.proposal:
        draft=st.text_area('Review or edit the draft',value=st.session_state.proposal,height=280,key='draft_'+str(hash(st.session_state.proposal)))
        st.download_button('Download draft',draft,file_name='summary.md',mime='text/markdown')
        a,b=st.columns(2)
        if a.button('Approve and save summary',type='primary'):
            try:
                result=run(save_approved(draft))
                if result['error']:
                    st.error('MCP rejected the write. Check whether summary.md already exists.'); st.json(result)
                else:
                    st.success('MCP confirmed summary.md was created.'); st.json(result)
                    st.session_state.proposal=None
            except Exception as exc:
                st.error(f'Save failed: {type(exc).__name__}')
        if b.button('Discard draft'):
            st.session_state.proposal=None; st.rerun()
    else:
        st.write('No draft awaiting approval. Ask the AI agent to draft a summary from the notes.')
