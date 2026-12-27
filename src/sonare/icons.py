"""Icons Lucide lacks."""

from ardor import icons

# The hang-up sign of phones is the handset laid down; Lucide only has it struck through.
HANG_UP = 'hang-up'
# shortcut: Ardor has no public way to add an icon; use it when it does.
icons._all()[HANG_UP] = f'<g transform="rotate(135 12 12)">{icons.icon_svg("phone")}</g>'
