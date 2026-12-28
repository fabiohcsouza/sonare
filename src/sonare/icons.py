"""Icons Lucide lacks."""

from ardor import icons

# The hang-up sign of phones is the handset laid down; Lucide only has it struck through.
HANG_UP = 'hang-up'
# shortcut: Ardor has no public way to add an icon; use it when it does.
icons._all()[HANG_UP] = f'<g transform="rotate(135 12 12)">{icons.icon_svg("phone")}</g>'

# The logo of `docs/assets/icons/sonare.svg`, without its square: five bars, on a 24 grid.
LOGO = 'sonare'
icons._all()[LOGO] = '<path stroke-width="2.5" d="M3 9.5v5M7.5 6v12M12 2v20M16.5 7v10M21 10v4"/>'
