"""Classic drawn with an unsteady hand: every line wobbles a little, as on a whiteboard. Loaded by Diagram(..., style="sketch")."""
from diagram import Diagram


class Style(Diagram):
    def _defs(self):
        return ('<defs><filter id="rough" x="-2%" y="-2%" width="104%" height="104%"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="4" result="n"/>'
                '<feDisplacementMap in="SourceGraphic" in2="n" scale="3.2" xChannelSelector="R" yChannelSelector="G"/></filter></defs>')

    def _body(self):
        return '<g filter="url(#rough)">' + super()._body() + '</g>'

    def _frame(self, nodes, edges, caption):
        return '<g filter="url(#rough)">' + super()._frame(nodes, edges, caption) + '</g>'
