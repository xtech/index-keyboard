"""Print three matching pairs of low caps and captive plungers."""
from shell import Part, HERE, save

CAP_Z, STEM_Z = 25.4, 24.0


def block(p, title, x, y, z, width, length, height, op):
    p.add('solid.box', name=title, corner=[x,y,z], length=width, width=length,
          height=height, operation=op)


def thumb_cap():
    # Print the flat thumb face down. The open socket keys the plunger
    # after it has passed through the guide from the underside.
    p = Part(diameter=14.0, height=CAP_Z-22.2, socket=1.8)
    p.add('solid.cylinder',name='Thumb pad',base=[0,0,0],diameter='diameter',
          height='height',operation='new')
    p.add('solid.chamfer',name='Shoulder',distance=1.05,edges=[[7,0,0]])
    p.add('solid.fillet',name='Top roll',radius=.65,edges=[[7,0,1.05]])
    p.add('solid.fillet',name='Skirt',radius=.55,edges=[[7,0,CAP_Z-22.2]])
    block(p,'Stem socket',-4,-2.2,'height - socket',8,4.4,'socket + 1','cut')
    p.add('solid.fillet',name='Socket corners',radius=1.05,
          edges=[[u*4,v*2.2,CAP_Z-23.2] for u in (-1,1) for v in (-1,1)])
    return p


def click():
    # Flat end seats in the cap. The lower face rides on the switch without
    # preload. The two 45 degree ramps catch the underside on pull-out.
    p = Part(length=STEM_Z-11.9)
    block(p,'Plunger',-3.8,-2,0,7.6,4,'length','new')
    p.add('solid.fillet',name='Guide runners',radius=.9,
          edges=[[u*3.8,v*2,2.1] for u in (-1,1) for v in (-1,1)])
    for sign in (-1,1):
        p.add('sketch.create', name=f'Ear {sign}', plane='XZ',offset=-1)
        pts=[[sign*x,z-STEM_Z] for x,z in [(3.2,20.15),(3.8,20.15),(5.2,18.75),
                                             (5.2,17.65),(3.2,17.65)]]
        p.add('sketch.line', points=pts, closed=True, infer=False)
        p.add('sketch.constraint.fix',entities=[f'l{i+1}' for i in range(len(pts))],fixed=True)
        p.add('sketch.solve')
        p.add('sketch.finish')
        p.add('solid.extrude',name=f'Catch {sign}',distance=2,operation='join')
    return p


if __name__ == '__main__':
    for name,factory in [('button',thumb_cap), ('click',click)]:
        save(factory(), HERE/'pointer', name)
