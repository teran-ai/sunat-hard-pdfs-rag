from scripts.review_tables import schedule_rows

TEXT = """2025, de acuerdo con el siguiente cronograma:
ÚLTIMO DÍGITO FECHA DE
0 27 de mayo de 2026
3 1 de junio de 2026
Buenos Contribuyentes y sujetos no
10 de junio de 2026
Artículo 6.- Plazos"""


def test_schedule_rows_split_digit_and_date_and_keep_other_lines_as_they_are():
    assert schedule_rows(TEXT) == [
        ("", "ÚLTIMO DÍGITO FECHA DE"),
        ("0", "27 de mayo de 2026"),
        ("3", "1 de junio de 2026"),
        ("", "Buenos Contribuyentes y sujetos no"),    # the known split cell stays as extracted
        ("", "10 de junio de 2026"),
    ]


def test_no_schedule_no_rows():
    assert schedule_rows("texto sin cronograma") == []
