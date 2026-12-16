"""Command-line entry point for checking MCP without a browser or API key."""
import argparse
import asyncio
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from mcp_host import demo, inspect, ask

async def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['inspect','course','notes','ask'],default='inspect')
    p.add_argument('--question',default='Which course covers MCP, and when is its deadline?')
    a=p.parse_args()
    if a.mode=='inspect':
        print(json.dumps(await inspect(),indent=2,ensure_ascii=False))
        return
    if a.mode=='ask':
        load_dotenv(Path(__file__).with_name('.env'))
        key=os.getenv('GROQ_API_KEY')
        if not key:
            p.error('Set GROQ_API_KEY in .env or select a no-key demo.')
        result=await ask(a.question,key,os.getenv('GROQ_MODEL','openai/gpt-oss-20b'))
    else:
        result=await demo('Course lookup' if a.mode=='course' else 'Read course notes')
    print(result.text)
    print('\nTool activity:\n'+json.dumps(result.trace,indent=2,ensure_ascii=False))

if __name__=='__main__':
    asyncio.run(asyncio.wait_for(main(),timeout=240))
