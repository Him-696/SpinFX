"""Real HTTP companion routes, temporary project and loopback destinations."""
from copy import deepcopy
from pathlib import Path
import sys
import time
import unittest
import asyncio
import tempfile
import json
from unittest.mock import patch
from aiohttp.test_utils import TestClient, TestServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / "spinfx"))

import app, companion, composer
from engine import BASE, EFFECTS

class Api(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)
        s=self.s=app.SpinFX(self.path)
        cfg=s.cfg
        cfg["audio"]["sendspin"]=False
        s.audio=s.receiver(cfg)
        first=cfg['outputs'][0]
        first.update(name='Study',host='127.0.0.18',mode='rgbw',pixels=180,
                     brightness=.52,effect='mix_keyhole')
        first['device'].update(limit=65,hold_ms=10000)
        cfg['outputs'].append(dict(deepcopy(first),id='wall',rows=15,name='Panel',host='127.0.0.19'))
        cfg['outputs'].append(dict(deepcopy(first),id='desk',name='Desk lamp',host='127.0.0.20',protocol='govee',mode='rgb'))
        cfg['outputs'].append(dict(deepcopy(first),id='native',name='Native',host='127.0.0.21',native=True))
        cfg['outputs'].append(dict(deepcopy(first),id='blank',name='Not set up',host=''))
        cfg['presets']=deepcopy(app.STARTERS)
        cfg['presets']['Night']=dict(deepcopy(cfg['presets']['Soft focus']),brightness=.14)
        design=deepcopy(composer.describe()['templates'][0])
        design.update(name="Energy")
        cfg['presets']['Custom']=dict(deepcopy(cfg['presets']['Soft focus']),composition=design)
        app.validate_config(cfg)
        self.before=deepcopy(cfg)
        await s.start()
        self.addAsyncCleanup(s.close)
        self.http=TestClient(TestServer(app.application(s)))
        await self.http.start_server()
        self.addAsyncCleanup(self.http.close)
    async def status(self):
        r=await self.http.get('/api/companion')
        self.assertEqual(r.status,200)
        return await r.json()
    async def put(self, data,code=200,room='main'):
        r=await self.http.put('/api/companion/'+room,json=data)
        self.assertEqual(r.status,code,await r.text())
        doc=await r.json()
        if code==200:self.assertEqual(doc,{'ok':True})
        else:self.assertTrue(doc['error'])
    async def test_status_scope(self):
        s=await self.status()
        self.assertTrue(s['ready'])
        self.assertEqual(s['version'],'1.5.0-beta.2')
        self.assertFalse(s['receiving'])
        self.assertEqual(s['source'],'Idle')
        a,b,c,d,e=s['outputs']
        self.assertEqual([len(v["effects"]) for v in [a,b,c]],[86,100,86])
        self.assertEqual(a['brightness'],52)
        self.assertEqual(d['state'],'WLED native')
        self.assertFalse(e['configured'])
        self.assertIsNone(a['max_gap_ms'])
        self.assertIsNone(a['latency_ms'])
        self.assertIn('Neon quay',b['presets'])
        self.assertNotIn('Neon quay',a['presets'])
        for val in ['127.0.0.', 'server_url', 'player_id','udp_peer','group_name','"artist"','"title"']:
            self.assertNotIn(val,json.dumps(s))
    async def test_preset_edit_and_persistence(self):
        await self.put(dict(preset='Soft focus'))
        self.assertEqual((await self.status())['outputs'][0]['brightness'],52)
        await self.put(dict(preset='Night'))
        await self.put(dict(preset='Night'))
        current=(await self.status())['outputs'][0]
        self.assertEqual((current['preset'],current['brightness']),('Night',14))
        self.assertEqual(self.s.cfg['revision'],2)
        await self.put(dict(effect='Crossfire'))
        self.assertIsNone((await self.status())['outputs'][0]['preset'])
        loaded=app.SpinFX(self.path).cfg
        self.assertEqual(loaded['outputs'][0]['effect'],'mix_ray_crossfire')
        self.assertEqual(loaded['outputs'][0]['device'],self.before['outputs'][0]['device'])
        self.assertEqual(loaded['outputs'][1:],self.before['outputs'][1:])
        self.assertEqual(loaded['presets'],self.before['presets'])
    async def test_colliding_name_and_matrix(self):
        await self.put({'preset':'Custom'})
        custom=(await self.status())['outputs'][0]
        self.assertEqual((custom['effect'],custom['custom']),('Energy',True))
        await self.put({'effect':'Energy'})
        self.assertFalse((await self.status())['outputs'][0]['custom'])
        await self.put({'effect':'Night Harbour'},room='wall')
        self.assertEqual((await self.status())['outputs'][1]['effect'],'Night Harbour')
        await self.put({'preset':'Neon quay'},room='wall')
        self.assertEqual((await self.status())['outputs'][1]['preset'],'Neon quay')
    async def test_every_built_in_and_preset_choice(self):
        for i in (0,1,2):
            room=self.s.cfg['outputs'][i]
            opts=(await self.status())['outputs'][i]
            for key,entries in [('effect',opts['effects']),('preset',opts['presets'])]:
                for value in entries:
                    data=companion.change(self.s.cfg,room['id'],{key:value}) or self.s.cfg
                    app.validate_config(data)
                    result=companion.output_record(data['outputs'][i],data['presets'],{})
                    self.assertEqual(result[key],value)
        self.assertEqual(self.s.cfg,self.before)
    async def test_disabled_and_invalid_controls(self):
        for bad in [dict(host='127.0.0.1'),dict(active=1),dict(brightness=True),dict(brightness=3.5),
                    dict(brightness=-1),dict(brightness=101),dict(effect=''),dict(effect='Night Harbour'),
                    dict(preset='Neon quay'),{},[],dict(active=True,brightness=30),dict(preset=['a'])]:
            await self.put(bad,400)
        await self.put(dict(active=True),409,'native')
        await self.put(dict(brightness=20),409,'blank')
        await self.put(dict(active=False),404,'deleted')
        self.assertEqual(self.s.cfg,self.before)
        self.assertFalse(self.s.path.exists())
    async def test_serialisation_and_stale_editor(self):
        old=deepcopy(self.s.cfg)
        await asyncio.gather(self.put({'brightness':32}),self.put({'active':True}),
                             self.put({'effect':'Energy'}),self.put({'brightness':7},room='wall'))
        main,wall,*_=(await self.status())['outputs']
        self.assertEqual((main['active'],main['brightness'],main['effect'],wall['brightness']),(True,32,'Energy',7))
        self.assertEqual((await self.http.post('/api/save',json=old)).status,409)
        await self.put({'active':False})
        self.assertEqual(self.s.cfg['revision'],5)
    async def test_audio_routes_and_health(self):
        with patch.object(self.s.audio,'status',return_value=dict(source='sendspin',connected=True,synced=True,playing=True)):
            self.assertTrue((await self.status())['synced'])
            self.s.engine.tabstamp=time.monotonic()
            self.assertEqual((await self.status())['source'],'Browser tab')
            self.s.engine.tabstamp=0
        for src,label in companion.SOURCES.items():
            with patch.object(self.s.audio,'status',return_value=dict(source=src,playing=src!='idle')):
                self.assertEqual((await self.status())['source'],label)
        await self.put({'active':True})
        stats=[dict(id='main',frames_per_second=59.8,frames=24,max_gap_ms=22.3,latency={'state':'healthy','median_ms':8.4})]
        with patch.object(self.s,'live_outputs',return_value=stats):
            a=(await self.status())['outputs'][0]
            self.assertEqual((a['fps'],a['latency_ms'],a['max_gap_ms']),(59.8,8.4,22.3))
            stats[0].update(error='unavailable')
            a=(await self.status())['outputs'][0]
            self.assertEqual((a['state'],a['latency_ms'],a['fps']),('Send error',None,None))
    async def test_unchanged_130_project(self):
        raw=json.dumps(self.before,indent=2).encode()
        self.s.path.write_bytes(raw)
        cfg,_=app.load_project(self.s.path)
        self.assertEqual(cfg,self.before)
        self.assertEqual(self.s.path.read_bytes(),raw)
        self.assertEqual(self.s.cfg,self.before)

    async def test_independent_strips_preserved_through_ha(self):
        cfg=deepcopy(self.s.cfg)
        item=cfg['outputs'][0]
        parts=[dict(start=1,end=55,bands=1,effect='studio'),
               dict(start=180,end=70,bands=12,effect='energy')]
        item.update(strips=parts,react_bands=1)
        self.assertEqual((await self.http.post('/api/save',json=cfg)).status,200)
        await self.put(dict(preset='Soft focus'))
        self.assertEqual((await self.status())['outputs'][0]['preset'],'Soft focus')
        await self.put(dict(effect='Crossfire'))
        await self.put(dict(brightness=25))
        await self.put(dict(effect='Night Harbour'),room='wall')
        updated=app.SpinFX(self.path).cfg
        main,wall,*rest=updated['outputs']
        self.assertEqual(main['strips'],parts)
        self.assertEqual(main['react_bands'],1)
        self.assertEqual(main['effect'],'mix_ray_crossfire')
        self.assertEqual(main['brightness'],.25)
        self.assertNotEqual(wall['effect'],main['effect'])
        self.assertEqual(rest,self.before['outputs'][2:])
        self.assertNotIn('strips',updated['presets']['Soft focus'])
