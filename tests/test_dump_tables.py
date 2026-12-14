import csv

from scripts.dump_tables import PAGES, write_tables


def test_one_csv_per_table_with_empty_cells_kept(tmp_path):
    tables = [[["Renta neta anual", "Tasa"], ["Hasta 15 UIT", "10%"], [None, "29,50%"]], [["a"]]]
    paths = write_tables(tables, tmp_path, "dl1269-p004")
    assert [p.name for p in paths] == ["dl1269-p004-t1.csv", "dl1269-p004-t2.csv"]
    with open(paths[0], newline="", encoding="utf-8-sig") as f:
        assert list(csv.reader(f)) == [["Renta neta anual", "Tasa"], ["Hasta 15 UIT", "10%"], ["", "29,50%"]]


def test_the_requested_pages():
    assert PAGES == ((1, 4), (4, 3), (6, 3), (6, 14), (7, 63))
