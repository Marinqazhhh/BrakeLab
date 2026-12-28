"""Export one hard-braking case as open-loop OpenSCENARIO XML 1.1.
Replay the previously determined brake schedule. This is NOT a TTC controller.
"""
from pathlib import Path
import xml.etree.ElementTree as ET
import csv
ROOT=Path(__file__).resolve().parent

def sub(node,tag,**attrs):
    return ET.SubElement(node,tag,{k:str(v) for k,v in attrs.items()})

def trigger(parent, name, t, stop=False):
    group=sub(sub(parent,'StopTrigger' if stop else 'StartTrigger'),'ConditionGroup')
    c=sub(group,'Condition',name=name,delay=0,conditionEdge='none')
    sub(sub(c,'ByValueCondition'),'SimulationTimeCondition',value=t,rule='greaterOrEqual')

def speed(node,target,duration):
    action=sub(sub(sub(node,'PrivateAction'),'LongitudinalAction'),'SpeedAction')
    sub(action,'SpeedActionDynamics',dynamicsShape='linear' if duration else 'step',
        value=duration,dynamicsDimension='time')
    sub(sub(action,'SpeedActionTarget'),'AbsoluteTargetSpeed',value=target)

def export(row):
    assert row['kind']=='hard' and row['brake_on'] and row['speed']
    v,gap=float(row['speed']),float(row['gap'])
    r=ET.Element('OpenSCENARIO')
    sub(r,'FileHeader',revMajor=1,revMinor=1,date='2026-12-27T12:00:00',
        description=row['id']+' '+row['policy']+' open-loop replay',author='BrakeLab')
    sub(r,'ParameterDeclarations')
    sub(r,'CatalogLocations')
    sub(sub(r,'RoadNetwork'),'LogicFile',filepath='straight.xodr')
    actors=sub(r,'Entities')
    board=sub(r,'Storyboard')
    init=sub(sub(board,'Init'),'Actions')
    story=sub(board,'Story',name='RearEnd')
    act=sub(story,'Act',name='Braking')
    # Both references use offset +1.4 m to the bounding-box centre.
    # Therefore the s difference is the bumper clearance plus one 4.5 m car.
    for car,s,t,b in [('Lead',20+gap+4.5,1.0,8.),('Ego',20.,1.+float(row['brake_on']),float(row['brake']))]:
        vehicle=sub(sub(actors,'ScenarioObject',name=car),'Vehicle',name=car+'Car',vehicleCategory='car')
        box=sub(vehicle,'BoundingBox')
        sub(box,'Center',x=1.4,y=0,z=.75)
        sub(box,'Dimensions',width=1.8,length=4.5,height=1.5)
        sub(vehicle,'Performance',maxSpeed=80,maxAcceleration=10,maxDeceleration=10)
        ax=sub(vehicle,'Axles')
        for side,steer,x in [('FrontAxle',.5,2.8),('RearAxle',0,0)]:
            sub(ax,side,maxSteering=steer,wheelDiameter=.6,trackWidth=1.5,positionX=x,positionZ=.3)
        sub(vehicle,'Properties')
        p=sub(init,'Private',entityRef=car)
        pos=sub(sub(sub(p,'PrivateAction'),'TeleportAction'),'Position')
        sub(pos,'LanePosition',roadId=1,laneId=-1,offset=0,s=s)
        speed(p,v,0)
        group=sub(act,'ManeuverGroup',name=car+'Group',maximumExecutionCount=1)
        sub(sub(group,'Actors',selectTriggeringEntities='false'),'EntityRef',entityRef=car)
        event=sub(sub(group,'Maneuver',name=car+'Maneuver'),'Event',name=car+'Brake',priority='overwrite')
        speed(sub(event,'Action',name=car+'Stop'),0,v/b)
        trigger(event,car+'Time',round(t,8))
    trigger(act,'Start',0)
    trigger(board,'Finish',max(8.,round(t+v/b+1,8)),True)
    ET.indent(r)
    path=ROOT/'openx'/(row['id']+'_'+row['policy']+'.xosc')
    ET.ElementTree(r).write(path,encoding='utf-8',xml_declaration=True)
    parsed=ET.parse(path)
    assert len(parsed.findall('.//ScenarioObject'))==2
    assert (path.parent/parsed.find('.//LogicFile').get('filepath')).is_file()
    return path

if __name__=='__main__':
    with (ROOT/'results'/'runs.csv').open(encoding='utf-8') as f:
        rows=[r for r in csv.DictReader(f) if r['id']=='C051' and r['policy']!='coast']
    if len(rows)!=2 or not all(r['kind']=='hard' and r['gap']=='40' and r['speed']=='20' and r['lag']=='0.2' and r['brake_on'] for r in rows):
        raise SystemExit('Restore default grid for C051 export.')
    for row in rows: print(export(row))
