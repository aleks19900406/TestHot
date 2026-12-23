"""Steam menu in the order of the specification (UI_SW Tables, 'Steam menu'); the menu tree lists it alphabetically."""

STEAM_MENU_ORDER = ['strSubSteam1', 'strSubSousVide1', 'strSubBottomTop1', 'strSubHotAir1', 'strSubLargeGrillFan1']


def steam_menu_nodes(menu_tree):
    """Children of strSubSteam in the order of the specification; unknown nodes stay at the end."""
    return sorted(
        menu_tree['strSubSteam', 0].children,
        key=lambda node: STEAM_MENU_ORDER.index(node.name) if node.name in STEAM_MENU_ORDER else len(STEAM_MENU_ORDER),
    )
