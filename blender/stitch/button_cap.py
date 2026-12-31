# SPDX-License-Identifier: GPL-3.0-or-later
"""Keep the vertex parent on the sewn panel and seat the rigid head on the facing."""
import bpy


def seat(button,garment):
    tree=bpy.data.node_groups.new('Atelier • Button facing','GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name="Geometry",in_out=direction,socket_type="NodeSocketGeometry")
    def node(kind,x,y):
        n=tree.nodes.new(kind)
        n.location=(x,y)
        return n
    link=tree.links.new
    src=node("NodeGroupInput",-960,360)
    dst=node("NodeGroupOutput",920,360)
    info=node("GeometryNodeObjectInfo",-970,-120)
    info.transform_space='RELATIVE'
    info.inputs['Object'].default_value=garment
    pos=node("GeometryNodeInputPosition",-970,-420)
    coords=node("ShaderNodeSeparateXYZ",-790,-420)
    link(pos.outputs[0],coords.inputs[0])
    start=node("ShaderNodeCombineXYZ",-600,-400)
    link(coords.outputs["X"],start.inputs["X"])
    link(coords.outputs["Z"],start.inputs["Z"])
    start.inputs["Y"].default_value=-.045
    cast=node("GeometryNodeRaycast",-350,-60)
    link(info.outputs["Geometry"],cast.inputs["Target Geometry"])
    link(start.outputs[0],cast.inputs["Source Position"])
    cast.inputs["Ray Direction"].default_value=(0,1,0)
    cast.inputs["Ray Length"].default_value=.065
    # The nearest hit over the entire footprint drives one rigid displacement.
    stat=node("GeometryNodeAttributeStatistic",-100,120)
    stat.data_type='FLOAT'
    stat.domain='POINT'
    link(src.outputs[0],stat.inputs['Geometry'])
    link(cast.outputs['Is Hit'],stat.inputs['Selection'])
    link(cast.outputs['Hit Distance'],stat.inputs['Attribute'])
    def math(op,x,y,value,limit):
        n=node("ShaderNodeMath",x,y)
        n.operation=op
        link(value,n.inputs[0])
        n.inputs[1].default_value=limit
        return n.outputs[0]
    offset=math('SUBTRACT',100,100,stat.outputs['Min'],.04555)
    offset=math('MINIMUM',290,100,offset,0)
    # Empty samples yield zero. Leave the cap in place in that case.
    visible=math('GREATER_THAN',100,-150,stat.outputs['Min'],0)
    gate=node('ShaderNodeMath',480,70)
    gate.operation='MULTIPLY'
    link(offset,gate.inputs[0])
    link(visible,gate.inputs[1])
    delta=node('ShaderNodeCombineXYZ',650,70)
    link(gate.outputs[0],delta.inputs['Y'])
    move=node('GeometryNodeSetPosition',710,360)
    link(src.outputs[0],move.inputs[0])
    # The rear rings of the thread shank stay on the inner fabric.
    link(math('LESS_THAN',240,-350,coords.outputs['Y'],.0004),move.inputs['Selection'])
    link(delta.outputs[0],move.inputs['Offset'])
    link(move.outputs[0],dst.inputs[0])
    button.modifiers.new('Seat above facing','NODES').node_group=tree
