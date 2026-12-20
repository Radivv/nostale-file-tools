"""Command line: python -m nostale_tools <command> ...

  list   <archive.NOS>                          list the files in an archive
  unpack <archive.NOS> <out_dir>                decode every file into a folder (pictures become PNG)
  splash <EWSF.EWS> <out_dir>                   save the start-up pictures of the client
  names  <gtd_dir> <lang_dir> <out_dir> [lang]  build name tables (lang: uk, de, fr, es, it, pl, cz, tr, ...)
  gamedata <gtd_dir> <lang_dir> <out.json> [lang]  full item / monster / skill / buff data as JSON
  server-export <NostaleData> <out_dir> [lang]   decoded data, language files and map grids for a server
  modpack-create <game_folder> <out.ntmod> [name]  pack every change (files that have a .bak) into one file
  modpack-apply  <pack.ntmod> <game_folder>        put a pack on a client (originals kept as .bak)
  sounds <snd.pck> <out_dir>                     save every sound of the client as .wav
  report <gamedata.json> <kind> <out.csv>        difficulty | loot | unobtainable  (gamedata.json from "gamedata")
  gui    [archive.NOS]                          open the window (also when started with no command)
"""
import argparse
import sys

from . import __version__, gamedata, modpack, names, nos, splash, zlibnos


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] == "gui":
        from . import gui
        sys.argv = [sys.argv[0]] + argv[1:]
        return gui.main()
    p = argparse.ArgumentParser(prog="nostale_tools", description="Tools for NosTale client data files.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("gui", help="open the window")

    a = sub.add_parser("list", help="list the files in a .NOS archive")
    a.add_argument("archive")

    a = sub.add_parser("unpack", help="decode every file of a .NOS archive into a folder")
    a.add_argument("archive")
    a.add_argument("out_dir")

    a = sub.add_parser("gamedata", help="full item, monster, skill and buff data as JSON")
    a.add_argument("gtd_dir")
    a.add_argument("lang_dir")
    a.add_argument("out_json")
    a.add_argument("lang", nargs="?", default="uk")

    a = sub.add_parser("server-export", help="decoded data, language files and map grids for a server")
    a.add_argument("data_dir")
    a.add_argument("out_dir")
    a.add_argument("lang", nargs="?", default="uk")
    a = sub.add_parser("modpack-create", help="pack every change (files that have a .bak) into one file")
    a.add_argument("game_dir")
    a.add_argument("out_pack")
    a.add_argument("name", nargs="?", default="")
    a = sub.add_parser("modpack-apply", help="put a mod pack on a client")
    a.add_argument("pack")
    a.add_argument("game_dir")

    a = sub.add_parser("splash", help="save the start-up pictures stored in EWSF.EWS")
    a.add_argument("ewsf")
    a.add_argument("out_dir")

    a = sub.add_parser("names", help="build name tables from unpacked NSgtdData and NSlangData folders")
    a.add_argument("gtd_dir")
    a.add_argument("lang_dir")
    a.add_argument("out_dir")
    a.add_argument("lang", nargs="?", default="uk", help="language code in the file names (default: uk = English)")

    a = sub.add_parser("check", help="look for mistakes in the game data (exit code 1 when errors are found)")
    a.add_argument("data_dir", help="the NostaleData folder")
    a.add_argument("lang", nargs="?", default="uk")
    a.add_argument("--warnings", action="store_true", help="also print the warnings")

    a = sub.add_parser("sounds", help="save every sound of snd.pck as .wav")
    a.add_argument("pck")
    a.add_argument("out_dir")

    a = sub.add_parser("report", help="a report as a table: difficulty, loot or unobtainable")
    a.add_argument("gamedata_json", help="made by the gamedata command")
    a.add_argument("kind", choices=("difficulty", "loot", "unobtainable"))
    a.add_argument("out_csv")

    args = p.parse_args(argv)
    if args.cmd == "sounds":
        from . import sounds
        n = sounds.Pack(args.pck).extract_all(args.out_dir)
        print(f"{n} sounds -> {args.out_dir}")
        return 0
    if args.cmd == "report":
        return report(args.gamedata_json, args.kind, args.out_csv)
    if args.cmd == "check":
        from . import checks
        found = checks.run_folder(args.data_dir, args.lang)
        errors = [r for r in found if r["level"] == checks.ERROR]
        for r in (found if args.warnings else errors):
            print(f"{r['level']:7}  {r['group']:22}  {r['text']}")
        print(f"{len(errors)} errors, {len(found) - len(errors)} warnings")
        return 1 if errors else 0
    if args.cmd == "list":
        if zlibnos.is_zlib_archive(args.archive):
            kind, entries = zlibnos.read_archive(args.archive)
            print(f"# {zlibnos.KINDS.get(kind, kind)}, {len(entries)} files")
            for e in entries:
                print(f"{e.id:10}  {'zlib' if e.compressed else 'raw ':4}  {e.size:9}")
        else:
            for e in nos.read_archive(args.archive):
                print(f"{e.number:5}  {'dat' if e.is_dat else 'lst':3}  {len(e.data):9}  {e.name}")
    elif args.cmd == "unpack":
        if zlibnos.is_zlib_archive(args.archive):
            files = zlibnos.unpack(args.archive, args.out_dir)
        else:
            files = nos.unpack(args.archive, args.out_dir)
        print(f"{len(files)} files -> {args.out_dir}")
    elif args.cmd == "gamedata":
        data = gamedata.build(args.gtd_dir, args.lang_dir, args.lang)
        gamedata.save(data, args.out_json)
        print(", ".join(f"{len(v)} {k}" for k, v in data.items() if isinstance(v, list)), "->", args.out_json)
    elif args.cmd == "server-export":
        for k, v in modpack.server_export(args.data_dir, args.out_dir, args.lang).items():
            print(f"{k:16} {v}")
    elif args.cmd == "modpack-create":
        res = modpack.create(modpack.find_pairs(args.game_dir), args.out_pack, args.name)
        for k, v in res.items():
            print(f"{k:32} {v}")
        print("nothing changed" if not res else f"-> {args.out_pack}")
    elif args.cmd == "modpack-apply":
        for k, v in modpack.apply(args.pack, args.game_dir).items():
            print(f"{k:32} {v}")
    elif args.cmd == "splash":
        files = splash.extract(args.ewsf, args.out_dir)
        print(f"{len(files)} pictures -> {args.out_dir}")
    elif args.cmd == "names":
        for name, rows in names.build(args.gtd_dir, args.lang_dir, args.out_dir, args.lang).items():
            print(f"{name:18} {rows:6} rows")
    return 0


def report(gd_path: str, kind: str, out: str) -> int:
    import csv
    import json
    from . import analysis
    with open(gd_path, encoding="utf-8") as f:
        raw = json.load(f)
    gd = {k: {str(x.get("vnum")): x for x in raw.get(k, [])} for k in ("items", "monsters")}
    if kind == "difficulty":
        rows = analysis.difficulty(gd["monsters"])
    elif kind == "loot":
        rows = analysis.economy(gd["monsters"], gd["items"])
    else:
        drops: dict[int, list[int]] = {}
        for m in gd["monsters"].values():
            drops[int(m["vnum"])] = [int(d["item"]) for d in m.get("drops", [])]
        rows = [{"vnum": v, "name": gd["items"][str(v)].get("name", ""), "type": gd["items"][str(v)].get("type", "")}
                for v in analysis.unobtainable(gd["items"], drops, None)]
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";")
            w.writeheader()
            w.writerows(rows)
    print(f"{len(rows)} rows -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
