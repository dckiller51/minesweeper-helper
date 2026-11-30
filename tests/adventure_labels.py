"""Expected cells of the Adventure captures in tests/data/adventure, on the
full grid that covers the capture (first full cell at the lattice phase).

    .  dirt block (covered)          0  dark floor, no number (unknown:
                                        a monster can hide there)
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
}
