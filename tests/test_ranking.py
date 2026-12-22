"""The ranking page: one SELECT, safe texts."""
from nostale_tools import ranking


def test_sql():
    s = ranking.to_sql("Las $rg$ </script>", maps={2: "Meadow's $rg$", 1: "NosVille"}, top=5000)
    assert s.count("SELECT") >= 5 and "LIMIT 1000" in s and "$rgx$" in s and "(1,$rg$NosVille$rg$),(2,$rgx$Meadow's $rg$$rgx$)" in s
    assert "Las $rg$ \\u003c/script>" in s and '"Authority" = 0' in s
    assert all(w not in s.upper() for w in ("DELETE", "UPDATE ", "INSERT", "DROP "))
    assert "'places', (" in s and "'places', (" not in ranking.to_sql("x", places=False)


def test_command():
    c = ranking.command("C:\\pg\\psql.exe", 5)
    assert "/t 300" in c and '"C:\\pg\\psql.exe"' in c and c.count("\r\n") == c.count("\n")
