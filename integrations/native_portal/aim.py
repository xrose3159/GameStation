"""Convert an explicitly selected current-screen pixel to a camera rotation.

Only the rendered camera matrix is used. No collision trace, world entity,
portal surface or destination is queried or chosen by this helper.
"""
import math


def screen_turn(state, x, y, width=1280, height=720):
    for value, maximum, name in ((x, width-1, 'x'), (y, height-1, 'y')):
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=maximum:
            raise ValueError(f'{name} must be a finite current-screen coordinate in 0..{maximum}')
    projection=state.get('camera_projection',{})
    matrix=projection.get('world_to_clip',[])
    if not projection.get('available') or len(matrix)!=16 or any(type(v) not in (int,float) or not math.isfinite(v) for v in matrix):
        raise ValueError('Rendered camera projection unavailable; use control and inspect the next screenshot')
    def ray(px,py):
        nx=2*px/width-1;ny=1-2*py/height
        a=[matrix[i]-nx*matrix[12+i] for i in range(3)]
        b=[matrix[4+i]-ny*matrix[12+i] for i in range(3)]
        d=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
        norm=math.sqrt(sum(v*v for v in d))
        if norm<1e-8:raise ValueError('Rendered camera projection is degenerate')
        front=sum(d[i]*matrix[12+i] for i in range(3))
        if abs(front)<1e-8:raise ValueError('Rendered camera has no forward ray')
        if front<0:d=[-v for v in d]
        return math.degrees(math.atan2(d[1],d[0])), -math.degrees(math.atan2(d[2],math.hypot(d[0],d[1])))
    def delta(a,b):return (a-b+180)%360-180
    yaw,pitch=ray(width/2,height/2)
    # A native shot adds view punch to the rendered camera while leaving the
    # control angle unchanged. Validate that measured offset, not a larger
    # arbitrary tolerance. Unexplained camera mismatches still fail closed.
    punch=projection.get('view_punch_degrees')
    expected_yaw,expected_pitch=state['view_yaw'],state['view_pitch']
    if punch is not None:
        if (not isinstance(punch,dict) or punch.get('available') is not True or
            any(type(punch.get(k)) not in (int,float) or not math.isfinite(punch[k]) for k in ('yaw','pitch','roll'))):
            raise ValueError('Rendered camera view punch unavailable; use control and inspect the next screenshot')
        expected_yaw+=punch['yaw'];expected_pitch+=punch['pitch']
    if abs(delta(yaw,expected_yaw))>.5 or abs(pitch-expected_pitch)>.5:
        raise ValueError('Rendered camera and paused view disagree; use control to observe again before pixel aiming')
    yaw,pitch=ray(x,y)
    if not -89<=pitch<=89:raise ValueError('Selected point exceeds the native pitch limit; choose a nearer point')
    return {'yaw':delta(yaw,state['view_yaw']),'pitch':pitch-state['view_pitch']}
