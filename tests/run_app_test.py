"""Opens the app in Chrome, uploads a clip, sets four marks, runs the automatic tool and prints each vehicle.
Usage: python tests/run_app_test.py clip.mp4 '{"a1":[x,y],"a2":[x,y],"b1":[x,y],"b2":[x,y]}'   (needs: pip install playwright, and Chrome)
The check in real_video_check.csv used input_video.mp4 from github.com/ahmetozlu/vehicle_counting_tensorflow (not included here) with
marks {"a1":[222,185],"a2":[365,178],"b1":[278,290],"b2":[520,280]}. That camera looks along the road, so the set-up check is switched off for the test."""
import asyncio,json,sys,os,http.server,threading,functools
from playwright.async_api import async_playwright
APP=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','app')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8766),functools.partial(Q,directory=APP)); threading.Thread(target=srv.serve_forever,daemon=True).start()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(channel='chrome',args=['--no-sandbox']); pg=await b.new_page()
        await pg.goto('http://127.0.0.1:8766/#speed'); await pg.set_input_files('#vid',sys.argv[1]); await pg.wait_for_selector('#tool:not([hidden])')
        await pg.evaluate("m=>{SC.setupCheck=()=>({ok:true,msg:'off for test'});__sc.setMarks(m)}",json.loads(sys.argv[2])); await pg.click('#auto')
        await pg.wait_for_function("!document.getElementById('auto').disabled",timeout=900000); print(await pg.inner_text('#amsg'))
        for r in await pg.evaluate("__sc.list.map(r=>[r.cls,+r.kmh.toFixed(1),+r.t0.toFixed(2),+r.t1.toFixed(2)])"): print(r)
        await b.close()
asyncio.run(main())
