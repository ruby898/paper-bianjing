"""Export moving parts of people embedded in a folded street scene."""
from mathutils import Vector
from card_lib import Card
from paper_citizen import sleeve


class GestureCard(Card):
    """Author pieces in the same coordinates as the host, with local joint origins."""

    def __init__(self):
        super().__init__()
        self.joints = []

    def joint(self, gesture, pivot, yaw=0):
        child = Card()
        self.joints.append((child, gesture, pivot, yaw))
        return child

    def gripping_arm(self, target, shoulder, elbow, hand, color, rod):
        """Articulate both halves of a sleeve around a fixed palm on another moving part."""
        anchor = next(p for card, _, p, _ in self.joints if card is target)
        upper = self.joint('upper_arm', shoulder)
        forearm = self.joint('grip', elbow)
        upper.forearm = forearm
        target.is_grip_target = True
        upper.anchor = target
        upper.grip = list(Vector(hand) - Vector(anchor))
        rod(upper, shoulder, elbow, .03, color)
        axis = (Vector(hand)-Vector(elbow)).normalized()
        wrist = Vector(hand)-axis*.021
        sleeve(forearm, lambda *p:p, elbow, wrist, color)
        # Folded thumb opposite the knuckles.
        across = axis.cross(Vector((0,0,1))).normalized()
        rod(forearm, wrist + across*.012, Vector(hand) + across*.013, .008, 'd79c70')

    def export(self, name):
        parent = super().export(name)
        slots = {id(c): i for i,(c,*_) in enumerate(self.joints)}
        for i, (card, gesture, (x, y, z), yaw) in enumerate(self.joints):
            card.vertices = [(a-x, b+z, h-y) for a, b, h in card.vertices]
            ob = card.export(f'{name}_{gesture}_{i}')
            ob.parent = parent
            ob.location = (x, -z, y)
            ob['gesture'] = gesture
            ob['facing'] = yaw
            if gesture == 'grip' or getattr(card, 'is_grip_target', False):
                ob['slot'] = i
            if gesture == 'upper_arm':
                ob['forearm'] = slots[id(card.forearm)]
                ob['anchor'] = slots[id(card.anchor)]
                ob['grip'] = card.grip
            if gesture == 'rein':
                ob['offset'] = card.offset
        return parent
