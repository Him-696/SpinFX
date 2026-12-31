"""Keep a performance separate from the owner's saved output and presets."""
from copy import deepcopy
import math
import numpy as np
from engine import Look, require


def create(output, spec, bank, starters, keys):
    require(isinstance(spec, dict), 'Choose your decks again.')
    require(not spec.keys() - {'queue', 'mode', 'count', 'fade', 'mix',
                               'colour', 'intensity', 'adaptive'}, 'Unknown show setting.')
    queue = spec.get('queue')
    require(type(queue) == list and 2 <= len(queue) <= 12, 'Choose 2 to 12 looks.')
    mode = spec.get('mode')
    require(mode in ('manual','seconds','beats','bars','auto'), 'Choose a transition clock.')
    require(mode != 'manual' or len(queue) == 2, 'Choose exactly two looks for A / B.')
    count, fade = spec.get('count'), spec.get('fade')
    require(type(count) is int and 1 <= count <= 256, 'Use a length between 1 and 256.')
    require(type(fade) is int and 0 <= fade <= 5000, 'Check fade duration.')
    require(type(spec.get('mix')) is int and 0 <= spec['mix'] <= 100, 'Check crossfade position.')
    require(spec.get('colour') in ('own','keep','spectrum','ratio','dominant'), 'Check colour rule.')
    require(type(spec.get('intensity')) is int and 0 <= spec['intensity'] <= 100, 'Check intensity.')
    require(type(spec.get('adaptive',False)) is bool, 'Check adaptive performance.')
    designs=[]
    for item in queue:
        require(type(item) is str and len(item)<=100,'Check playlist item.')
        if item=='current':
            preset=output
        elif item.startswith('user:'):
            preset=bank.get(item[5:])
        elif item.startswith('starter:'):
            preset=starters.get(item[8:])
        else:
            preset=None
        require(preset is not None,'A look is missing. Reload your list.')
        # A show cannot change output address, power, format, brightness, limits or wiring.
        design=deepcopy(output)
        design.update(deepcopy({k:preset[k] for k in keys}))
        if spec['colour']=='keep':
            for k in ('palette','stops'):
                design[k]=deepcopy(output[k])
            design['motion']['reactive_palette']='off'
        elif spec['colour']!='own':
            design['motion'].update(reactive_palette=spec['colour'],palette_mix=80)
        if output.get('strips'):
            # Decks only own the Studio range. Other ranges keep the saved
            # settings and stay on the original render clock during a show.
            first = design.pop('strips')[0]
            design['react_bands'] = first['bands']
            design['pixels'] = abs(first['end'] - first['start']) + 1
        design['intensity']*=spec['intensity']/100
        designs.append(design)
    return Show(designs, spec, bool(output.get('strips')))


class Show:
    def __init__(self, designs, spec, split=False):
        self.split = split
        self.preview_base = None
        self.fps = designs[0]['fps']
        self.spec=deepcopy(spec)
        self.mode=spec['mode']
        self.designs=designs
        self.index=0
        self.a=Look(designs[0])
        self.b=Look(designs[1]) if self.mode=='manual' else None
        self.position=spec['mix']/100 if self.mode=='manual' else 0.
        self.target=self.position
        self.elapsed=self.units=self.duration=self.fade_time=0.
        self.last_counts={}
        self.baseline=None
        self.requested=False
        self.reason='Manual' if self.mode=='manual' else 'Waiting for sound'
        self.transitions=0
        self.busy=0.
        self.quiet=0.
        self.throttle=False
        self.mixed={}

    def status(self):
        return dict(index=self.index,mode=self.mode,position=round(self.position*100),
                    elapsed=round(self.elapsed,2),units=int(self.units),reason=self.reason,
                    transitions=self.transitions,adaptive=self.throttle,
                    spec=dict(self.spec, mix=round(self.target*100)))

    def adapt(self,cost,interval):
        if not self.spec.get('adaptive') or self.fps <= 30:
            self.throttle = False
            self.busy = self.quiet = 0.
            return
        if not self.throttle:
            self.busy=max(0.,self.busy+(interval if cost>interval*.80 else -interval*2))
            if self.busy>=2.0:
                self.throttle=True
                self.quiet=0.
        else:
            # Require headroom at the original target, not just at 30 FPS.
            self.quiet=self.quiet+interval if cost < .55/self.fps else 0.
            if self.quiet>=5.:
                self.throttle=False
                self.busy=0.

    def resume(self):
        # Discard old pixels, delayed frames and detector state after a complete
        # stop. Keep queue position, fade progress, manual target and settings.
        self.a = Look(self.designs[self.index])
        if self.b is not None:
            self.b = Look(self.designs[(self.index + 1) % len(self.designs)])
        self.preview_base = None
        self.baseline = None
        self.last_counts = {}

    def skip(self,seconds):
        self.a.skip(seconds)
        if self.b:
            self.b.skip(seconds)
        self.last_counts={}
        if seconds>.4:
            self.baseline=None

    def _begin(self,reason):
        self.b=Look(self.designs[(self.index+1)%len(self.designs)])
        self.fade_time=self.position=0.
        self.duration=self.spec['fade']/1000
        self.reason=reason
        self.requested=False

    def advance(self,a,dt):
        music=a.get('music') or {}
        counts=music.get('counts') or {}
        beat,bar=(counts.get(k,0)>self.last_counts.get(k,counts.get(k,0)) for k in ('beat','downbeat'))
        self.last_counts=counts.copy()
        if a.get('attack_expired'):
            beat = bar = False
        if self.mode=='manual':
            self.position+=(self.target-self.position)*(-math.expm1(-dt/.033))
            if abs(self.target-self.position)<.001:
                self.position=self.target
            return
        if not self.b and self.requested:
            self._begin('Next look')
        if a.get('level',0)<=.012:
            if not self.b:
                self.reason='Waiting for sound'
            return
        if not self.b:
            self.elapsed+=dt
            unit=self.mode
            level=max(0,min(1,music.get('loudness',a['level'])))
            if self.baseline is None:
                self.baseline=level
            delta=level-self.baseline
            self.baseline+=(level-self.baseline)*(-math.expm1(-dt/2.6))
            if unit=='auto':
                # Length in beats. Prefer a phrase boundary or a change in energy.
                self.units+=int(beat)
                self.reason='Listening for a change' if beat or self.units else 'Waiting for a beat'
                if self.units>=self.spec['count'] and (bar or (beat and abs(delta)>.13)):
                    self._begin('Downbeat' if bar else 'Energy lift' if delta>0 else 'Break')
                elif beat and self.units>=self.spec['count']+8:
                    self._begin('Beat fallback')
            else:
                self.units+=dict(seconds=dt,beats=int(beat),bars=int(bar))[unit]
                self.reason=dict(seconds='Playing',beats='Following beats',bars='Following downbeats')[unit]
                if self.units+1e-8>=self.spec['count']:
                    self._begin('Crossfade')
        if self.b:
            self.fade_time+=dt
            self.position = (1. if self.fade_time + 1.e-9 >= self.duration
                             else self.fade_time / self.duration)
            if self.position>=1:
                self.index=(self.index+1)%len(self.designs)
                self.a,self.b=self.b,None
                self.transitions+=1
                self.position=self.elapsed=self.units=0.
                self.baseline=None

    def render(self,a,dt,output,master,preview=False,*,base=None):
        self.fps = output['fps']
        self.advance(a,dt)
        def draw(look):
            if look.o['brightness']!=output['brightness']:
                look.controls(dict(look.o,brightness=output['brightness']))
            look.master=master
            return look.render(a,dt,preview)
        left=draw(self.a)
        self.mixed=self.a.mixed
        image = left
        if self.b is not None:
            right = draw(self.b)
            if self.position >= 1:
                self.mixed = self.b.mixed
                image = right
            elif self.position > 0:
                # Both sides already respect the profile and brightness limits.
                image = np.rint(left*(1-self.position) + right*self.position).astype(np.uint8)
        if not self.split:
            return image
        if base is None:
            # Browser preview owns independent animation state and never needs
            # the physical output thread or access to its running effects.
            if self.preview_base is None:
                self.preview_base = Look(output)
            base = self.preview_base
        frame = np.zeros((output['pixels'], image.shape[1]), dtype=np.uint8)
        for i, (section, reverse, saved) in enumerate(base.parts):
            pixels = draw(saved) if i else image
            frame[section] = pixels[::-1] if reverse else pixels
        return frame
