"""Shared Blender placements in page coordinates. +z faces the road."""
from math import pi
import bpy
from mathutils import Quaternion


def group(name):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    return obj


def hinges(parent, prefix):
    def hinge(c, name, x, z, yaw=0, height=0, slope=0, sign=1, delay=.15):
        ob = c.export(prefix+name)
        ob.parent = parent
        ob.location = (x, -z, height)
        pitch = sign*(pi/2+slope) if height else 0
        ob.rotation_mode = 'QUATERNION'
        ob.rotation_quaternion = Quaternion((0,0,1),yaw) @ Quaternion((1,0,0),pitch)
        ob['hinge'] = True
        ob['foldAngle'] = -sign*slope if height else -sign*pi/2
        if height:
            ob['lift'] = height
        ob['delay'] = delay
        ob['wobble'] = .28

        return ob
    return hinge
