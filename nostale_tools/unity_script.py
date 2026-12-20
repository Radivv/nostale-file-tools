"""A map for Unity: every model once as OBJ, scene.json with the objects, and an editor script (C#) that
puts them into a Unity scene. Written from scratch for this project (MIT).
"""
import os

from . import models, zlibnos

CS = r"""// NosTale File Tools - puts a map exported with "Map for Unity" into the open scene.
// Copy the whole exported folder into Assets/, then: menu NosTale > Import map scene, and pick scene.json.
// Written from scratch for this project (MIT licence).
#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEngine;

public static class NosTaleMapImport
{
    [System.Serializable] public class Obj { public int model; public float[] pos; public float[] rot; public float scale; public float[] color; }
    [System.Serializable] public class Scene { public int map; public Obj[] objects; }

    [MenuItem("NosTale/Import map scene")]
    public static void Import()
    {
        string path = EditorUtility.OpenFilePanel("scene.json of an exported map", Application.dataPath, "json");
        if (string.IsNullOrEmpty(path)) return;
        string folder = Path.GetDirectoryName(path).Replace('\\', '/');
        int at = folder.IndexOf("/Assets");
        if (at < 0) { EditorUtility.DisplayDialog("NosTale", "Put the exported folder inside Assets first.", "OK"); return; }
        string assetFolder = folder.Substring(at + 1);
        Scene scene = JsonUtility.FromJson<Scene>(File.ReadAllText(path));
        var root = new GameObject("NosTale map " + scene.map);
        Undo.RegisterCreatedObjectUndo(root, "Import NosTale map");
        int done = 0, missing = 0;
        foreach (Obj o in scene.objects)
        {
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(assetFolder + "/models/model_" + o.model + ".obj");
            if (asset == null) { missing++; continue; }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(asset, root.transform);
            go.transform.localPosition = new Vector3(o.pos[0], o.pos[1], o.pos[2]);
            go.transform.localRotation = new Quaternion(o.rot[0], o.rot[1], o.rot[2], o.rot[3]);
            go.transform.localScale = Vector3.one * o.scale;
            done++;
        }
        Debug.Log("NosTale map " + scene.map + ": " + done + " objects placed, " + missing + " models missing.");
    }
}
#endif
"""


def write_unity(out: str, mid: int, scene, model_get, texture_of) -> dict:
    import json
    os.makedirs(os.path.join(out, "models"), exist_ok=True)
    objs, done, missing = [], set(), set()
    for n, _, _ in scene.objects():
        key = scene.model_key(n)
        if key not in done and key not in missing:
            m = model_get(key)
            if m is None or not m.objects:
                missing.add(key)
            else:
                models.write_obj(os.path.join(out, "models", f"model_{key}.obj"), [(f"model_{key}", m, None)],
                                 texture_of, zlibnos.png)
                done.add(key)
        if key in done:
            q = [v / 32767.0 for v in n.quat]
            b, g, r, a = n.color
            objs.append({"model": key, "pos": [round(v, 4) for v in n.pos], "rot": [round(v, 5) for v in q],
                         "scale": round(n.scale, 4), "color": [r / 255, g / 255, b / 255, a / 255]})
    with open(os.path.join(out, "scene.json"), "w", encoding="utf-8") as f:
        json.dump({"map": mid, "objects": objs}, f)
    os.makedirs(os.path.join(out, "Editor"), exist_ok=True)
    with open(os.path.join(out, "Editor", "NosTaleMapImport.cs"), "w", encoding="utf-8") as g:
        g.write(CS)
    with open(os.path.join(out, "README.txt"), "w", encoding="utf-8") as f:
        f.write(f"NosTale map {mid} for Unity, made by NosTale File Tools.\n\n1. Copy this folder into Assets/ of "
                "your Unity project.\n2. Menu NosTale > Import map scene, pick scene.json.\n\nThe models and "
                "textures come from your own game files - do not publish them.\n")
    return {"objects": len(objs), "models": len(done), "missing": len(missing)}


