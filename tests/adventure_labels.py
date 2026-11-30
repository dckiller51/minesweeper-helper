"""Expected cells of the Adventure captures in tests/data/adventure, on the
full grid that covers the capture (first full cell at the lattice phase).

    .  dirt block (covered)          0  bare floor, no number (a 0, or a
                                        monster/trap already met)
    1-8  number on the floor         #  wall, rock, outer frame, bottom bar
    u  item or character on floor    *  visible trap (spikes)
"""

DONJON1_A = """
01.1001.100001.....
0111001110001 2.....
0000000000u01......
0000#######01..####
0001 2.....#01..#...
0001......#01..#...
0001221...#01..#...
0000001...#01..#...
0000001...#01*.#...
###################
"""

DONJON2_START = """
############
#...#...#...
#...#.......
#u1.#...#...
#u00#...#...
#u0u#...#...
#000######..
#0u.........
#...........
#...........
############
"""

DONJON2_B = """
###########
#012*2.....
#01.2u.....
#01122.....
#0001....##
#0002.....#
#011#.....#
001.#.....#
1111#.....#
.100#.....#
###########
"""

DONJON14 = """
############
113........#
11...*.....#
012333220..#
0#####122..#
2#...#2.2..#
.#...#..211#
.#....u4310#
.#...#...100
.#...#...100
############
"""

DONJON14_LATE = """
###########
11002....10
.1002.3211.
11u0111000.
00#######00
000#0000#00
000#0000#00
10000000#00
10000000#00
10000000#00
###########
"""

DONJON1_B = """
122*.101.....
.2*321012....
12110001.....
0#####12.311.
0#.....2.2000
0#....2111000
0#....1000###
0#....2111000
1#....u1.2101
.#........101
#############
"""


def grid(text):
    rows = [r.replace(" ", "") for r in text.strip().splitlines()]
    assert len({len(r) for r in rows}) == 1, [len(r) for r in rows]
    return rows


EXPECTED = {
    "donjon1-a.png": grid(DONJON1_A),
    "donjon2-start.jpg": grid(DONJON2_START),
    "donjon2-b.jpg": grid(DONJON2_B),
    "donjon2-native.png": grid(DONJON2_B),      # same position, native 4K capture
    "donjon14.jpg": grid(DONJON14),
    "donjon1-b.jpg": grid(DONJON1_B),           # visible traps, cells of 85 px
    "donjon14-late.jpg": grid(DONJON14_LATE),   # late in the level: mostly bare floor
}
