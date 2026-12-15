from gomind.sgf import parse_collection, sgf_point
from scripts.import_classical import convert


def test_reads_setup_stones_and_variations():
    roots = parse_collection("Notes (see a website).\n(;SZ[19]AB[aa][ba]AW[ca]PL[B](;B[da];W[ea])(;B[ab]TR[ab]))")
    assert len(roots) == 1
    root = roots[0]
    assert root.properties["AB"] == ["aa", "ba"]
    assert [child.properties.get("B") for child in root.children] == [["da"], ["ab"]]


def test_sgf_points_and_passes():
    assert sgf_point("pd") == (15, 3)
    assert sgf_point("tt") is None
    assert sgf_point("") is None


def test_wrong_variation_becomes_a_refutation():
    root = parse_collection("(;SZ[19]AB[aa]AW[ba]PL[B](;B[ca];W[cb])(;B[ab]TR[ab];W[bb]))")[0]
    problem = convert(root, "qjzm")
    assert list(problem["tree"]["moves"]) == ["2,0"]
    assert problem["tree"]["refutations"]["0,1"] == [1, 1]


def test_white_to_play_problems_are_color_swapped():
    root = parse_collection("(;SZ[19]AB[aa]AW[ba]PL[W];W[ca])")[0]
    problem = convert(root, "xxqj")
    assert problem["board"][0][:2] == "WB"
    assert list(problem["tree"]["moves"]) == ["2,0"]
