#!/usr/bin/env python3
"""Fallback scripts for After Effects and Photoshop when their plugin (MCP) isn't
connected. Writes an ExtendScript (.jsx) the user runs from the app's menu.
Python standard library only.

After Effects: one comp per title in the plan (full-frame takeover cards or
transparent overlays, with a quick pop-in), queued for render with alpha.
    python3 tools/make_adobe_jsx.py aftereffects <EDIT_PLAN.json> [out.jsx]
    Run: After Effects > File > Scripts > Run Script File... > pick the .jsx, then click Render.

Photoshop: a thumbnail from a frame image plus short text (max ~4 words), saved as JPG.
    python3 tools/make_adobe_jsx.py photoshop <EDIT_PLAN.json> --frame <image> --text "3 COSTS" [out.jsx]
    Run: Photoshop > File > Scripts > Browse... > pick the .jsx.

Premiere Pro has no "run script" menu, so its fallback is importing the timeline:
python3 tools/make_xmeml.py (File > Import).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit_plan as ep  # noqa: E402

J = json.dumps


def ae_script(plan):
    fmt = plan["format"]
    fps = float(fmt["fps"])
    fd = ep.frame_duration(fmt["fps"])
    out_dir = ep.abspath(os.path.join(plan["output_dir"], "ae"), plan["_base"])
    titles = [{"text": t["text"], "dur": float((t["_e"] - t["_s"]) * fd),
               "takeover": t.get("style") == "takeover", "start": float(t["_s"] * fd)} for t in plan["titles"]]
    return """// Plerona Marketing Team: After Effects titles for "%(title)s"
// Run: File > Scripts > Run Script File... Then press Render in the Render Queue.
(function () {
  var W = %(w)d, H = %(h)d, FPS = %(fps)s;
  var OUT = %(out)s;
  var TITLES = %(titles)s;
  var folder = new Folder(OUT);
  if (!folder.exists) { folder.create(); }
  app.beginUndoGroup("Plerona titles");
  if (!app.project) { app.newProject(); }
  var made = 0;
  for (var i = 0; i < TITLES.length; i++) {
    var t = TITLES[i];
    var name = (i + 1 < 10 ? "0" : "") + (i + 1) + "_" + (t.takeover ? "takeover" : "overlay");
    var comp = app.project.items.addComp(name, W, H, 1, Math.max(t.dur, 0.5), FPS);
    if (t.takeover) { comp.layers.addSolid([0.06, 0.07, 0.1], "Background", W, H, 1); }
    var layer = comp.layers.addText(t.text);
    var doc = layer.property("Source Text").value;
    doc.fontSize = t.takeover ? Math.round(W * 0.11) : Math.round(W * 0.075);
    doc.fillColor = [1, 1, 1];
    doc.applyFill = true;
    doc.justification = ParagraphJustification.CENTER_JUSTIFY;
    layer.property("Source Text").setValue(doc);
    var y = t.takeover ? H * 0.5 : H * 0.3;  // overlays sit in the upper safe area
    layer.property("Transform").property("Position").setValue([W / 2, y]);
    var sc = layer.property("Transform").property("Scale");
    sc.setValueAtTime(0, [0, 0]);
    sc.setValueAtTime(4 / FPS, [110, 110]);
    sc.setValueAtTime(7 / FPS, [100, 100]);
    var rq = app.project.renderQueue.items.add(comp);
    var om = rq.outputModule(1);
    try { om.applyTemplate(t.takeover ? "High Quality" : "High Quality with Alpha"); } catch (e) {}
    om.file = new File(OUT + "/" + name + ".mov");
    made++;
  }
  app.endUndoGroup();
  alert("Made " + made + " title comp(s). Press Render in the Render Queue. Files go to:\\n" + OUT);
})();
""" % {"title": plan["title"].replace("\n", " "), "w": fmt["width"], "h": fmt["height"], "fps": "%g" % fps,
       "out": J(out_dir.replace("\\", "/")), "titles": J(titles)}


def ps_script(plan, frame, text):
    out = ep.abspath(os.path.join(plan["output_dir"], "%s_thumbnail.jpg" % plan["slug"]), plan["_base"])
    return """// Plerona Marketing Team: Photoshop thumbnail for "%(title)s"
// Run: File > Scripts > Browse... Crop, color and text only; never alters a face or body.
(function () {
  var FRAME = %(frame)s, TEXT = %(text)s, OUT = %(out)s;
  var f = new File(FRAME);
  if (!f.exists) { alert("Can't find the frame image:\\n" + FRAME); return; }
  var prev = app.preferences.rulerUnits;
  app.preferences.rulerUnits = Units.PIXELS;
  var doc = app.open(f);
  var w = doc.width.as("px"), h = doc.height.as("px");
  var s = Math.max(1280 / w, 720 / h);
  doc.resizeImage(UnitValue(Math.round(w * s), "px"), UnitValue(Math.round(h * s), "px"), null, ResampleMethod.BICUBIC);
  doc.resizeCanvas(UnitValue(1280, "px"), UnitValue(720, "px"), AnchorPosition.MIDDLECENTER);
  var layer = doc.artLayers.add();
  layer.kind = LayerKind.TEXT;
  var ti = layer.textItem;
  ti.contents = TEXT;
  ti.size = new UnitValue(110, "px");
  var c = new SolidColor(); c.rgb.red = 255; c.rgb.green = 255; c.rgb.blue = 255;
  ti.color = c;
  ti.justification = Justification.LEFT;
  ti.position = [new UnitValue(90, "px"), new UnitValue(200, "px")];  // top-left, away from the duration badge
  var outFile = new File(OUT);
  if (!outFile.parent.exists) { outFile.parent.create(); }
  var opts = new JPEGSaveOptions(); opts.quality = 10;
  doc.saveAs(outFile, opts, true, Extension.LOWERCASE);
  app.preferences.rulerUnits = prev;
  alert("Thumbnail saved:\\n" + OUT);
})();
""" % {"title": plan["title"].replace("\n", " "), "frame": J(frame.replace("\\", "/")), "text": J(text),
       "out": J(out.replace("\\", "/"))}


def main(argv):
    opts, args, i = {}, [], 0
    while i < len(argv):
        if argv[i] in ("--frame", "--text") and i + 1 < len(argv):
            opts[argv[i][2:]] = argv[i + 1]
            i += 2
            continue
        args.append(argv[i])
        i += 1
    if len(args) < 2 or args[0] not in ("aftereffects", "photoshop"):
        print("Usage: python3 tools/make_adobe_jsx.py aftereffects|photoshop <EDIT_PLAN.json> [out.jsx] "
              "[--frame image --text \"WORDS\"]")
        return 1
    app, plan = args[0], ep.load(args[1])
    if app == "aftereffects":
        if not plan["titles"]:
            print("This plan has no titles; no After Effects script needed.")
            return 0
        code = ae_script(plan)
        default = os.path.join(plan["output_dir"], "%s_after-effects.jsx" % plan["slug"])
    else:
        if not opts.get("frame"):
            print("Error: Photoshop needs --frame <image> (grab one with ffmpeg) and --text.")
            return 1
        code = ps_script(plan, ep.abspath(opts["frame"], plan["_base"]), opts.get("text", plan["title"])[:40])
        default = os.path.join(plan["output_dir"], "%s_photoshop-thumbnail.jsx" % plan["slug"])
    out = args[2] if len(args) > 2 else default
    ep.ensure_dir(out)
    with open(out, "w", encoding="utf-8") as f:
        f.write(code)
    print("Script saved: %s (%s > File > Scripts)" % (out, "After Effects" if app == "aftereffects" else "Photoshop"))
    return 0


if __name__ == "__main__":
    ep.run_cli(main)
