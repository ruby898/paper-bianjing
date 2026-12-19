"""Export moving parts of people embedded in a folded street scene."""
from card_lib import Card


class GestureCard(Card):
    """Author pieces in the same coordinates as the host, with local joint origins."""

    def __init__(self):
        super().__init__()
        self.joints = []

    def joint(self, gesture, pivot, yaw=0):
        child = Card()
        self.joints.append((child, gesture, pivot, yaw))
        return child

    def export(self, name):
        parent = super().export(name)
        for i, (card, gesture, (x, y, z), yaw) in enumerate(self.joints):
            card.vertices = [(a-x, b+z, h-y) for a, b, h in card.vertices]
            ob = card.export(f'{name}_{gesture}_{i}')
            ob.parent = parent
            ob.location = (x, -z, y)
            ob['gesture'] = gesture
            ob['facing'] = yaw
        return parent
