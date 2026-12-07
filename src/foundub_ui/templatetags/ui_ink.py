"""`{{ colour|label_ink }}`: the ink that reads on a colour somebody chose.

A recruiter picks their own label colour (recruiters.Recruiter.color, any hex).
c-avatar paints the initials on it, so the ink cannot be fixed: white initials
vanish on a light green (#99ff99), dark ones on a navy. The filter returns
'white' or 'fg' (the body text token), whichever has the higher WCAG contrast
against the colour. Every hex has at least 4.5:1 against one of the two, so
the initials read on any stored choice.

The same rule runs in the browser for live previews and the select list
(`window.uiLabelInk` in ui/static/ui/ui.js); keep the two in step.
"""
from functools import cache

from django import template

from foundub_ui import palette

register = template.Library()


@cache
def _fg_luminance() -> float:
    fg = next((t for t in palette.tokens() if t.name == 'fg'), None)
    if fg is None:
        raise ValueError('foundub_ui/static/foundub_ui/tokens.css: no --color-fg token; label_ink needs it')
    return palette._luminance(palette._linear_rgb(fg.shade.hex))


def label_ink_for(colour: str) -> str:
    """'white' or 'fg' for a hex colour; raises ValueError on anything else."""
    lum = palette._luminance(palette._linear_rgb(colour))
    on_white = (1.0 + 0.05) / (lum + 0.05)
    on_fg = (lum + 0.05) / (_fg_luminance() + 0.05)
    return 'white' if on_white >= on_fg else 'fg'


@register.filter
def label_ink(colour: object) -> str:
    if not colour:
        return ''
    return label_ink_for(str(colour))
