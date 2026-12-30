#set document(title: "GateMill · Bench guide", author: "GateMill", date: none)
#let ink = rgb("#12323a")
#let teal = rgb("#106660")
#let orange = rgb("#bc4716")
#let faint = rgb("#e7f2ef")
#let mist = rgb("#f2f5f4")
#let rule = rgb("#9fb8b6")
#let builds = ("and", "chain", "add1", "add4")
#let names = ("AND gate", "AND → XOR", "One bit", "Four bits")
#let repo = "https://github.com/OthmaneBlial/GateMill"
#set text(font: ("Inter", "Arial"), size: 10.2pt, fill: ink, lang: "en")
#set par(leading: 0.6em, spacing: 0.85em)
#let label(body) = text(size: 8pt, weight: 700, tracking: 0.09em, body)
#let paper = (top: 14mm, x: 15mm, bottom: 18mm)
#let foot = [#line(length: 100%, stroke: 0.5pt + rule)
  #v(1mm)
  #label[GateMill   /   BENCH GUIDE] #h(1fr) #label[PROTOTYPE   /   MM] #h(1fr) #label[#context counter(page).display("1")   /   10]]
#set page(paper: "a4", margin: paper, footer: foot, footer-descent: 35%)
#let title(kind, name) = [
  #text(fill: orange, label(kind))
  #v(2mm)
  #text(size: 26pt, weight: 750, tracking: -0.035em, name)
  #v(3mm)
]
#let sub(body) = block(above: 4mm, below: 2mm, text(fill: teal, size: 13pt, weight: 680, body))
#let photo(name, desc, width: 100%) = image("images/" + name + ".jpg", width: width, alt: desc)
#let note(body) = block(fill: faint, inset: 3.5mm, width: 100%, body)
#let chart(cols, cells, pad: 1.65mm) = {
  set text(size: 9pt)
  table(columns: cols, stroke: none, inset: (x: 2.4mm, y: pad), align: left + horizon,
    fill: (_, y) => if y == 0 { ink } else if calc.odd(y) { mist },
    ..cells.enumerate().map(((n, c)) => if n < cols.len() { text(fill: white, weight: 640, c) } else { c }))
}
#let data(name, file) = csv("../machines/" + name + "/" + file + ".csv", row-type: dictionary)
#let quantities(file) = {
  let lists = builds.map(n => data(n, file).map(r => (r.at(if file == "bom" {"stl"} else {"item"}), r.quantity)).to-dict())
  let keys = lists.map(d => d.keys()).flatten().dedup().sorted(
    key: k => if k.match(regex("^bar-[0-9][.]")) != none { k.replace("bar-", "bar-0") } else { k })
  let rows = keys.map(k => (k,) + lists.map(d => d.at(k, default: "–"))).flatten()
  if file == "bom" {
    rows += ([*Total printed pieces*],) + lists.map(d => strong(str(d.values().map(int).sum())))
  }
  chart((2.5fr, 1fr, 1.15fr, 1fr, 1fr), (if file == "bom" {"STL file"} else {"Hardware"},) + names + rows, pad: 1.33mm)
}

#text(fill: orange, label[ASSEMBLY   /   PRINT INVENTORY   /   TRIAL SHEETS])
#v(2mm)
#text(size: 42pt, weight: 765, tracking: -0.035em)[GateMill] #h(1fr) #text(size: 16pt, weight: 600)[The crank adder]
#v(3mm)
#photo("compare", "Exploded one-bit adder at left and the four-bit assembly at the read position at right.")
#text(size: 8pt)[CAD views from the STL files. The one-bit machine is open at SET. The four-bit machine shows 7 + 5 at READ.]
#v(4mm)
#sub[Build one stage at a time]
Use the parts list on page 2 and the assembly steps on pages 3–5. Begin with the AND gate. Check the two-gate chain before committing to the full stack. Map sheets follow in build order.
#chart((1fr, 1fr, 1fr, 1fr), names + ("Page 6  /  244 mm", "Page 7  /  284 mm", "Page 8  /  244 mm", "Page 9  /  484 mm"))
#sub[Prepare the bench]
Allow for a 168 × 168 mm base, the crank projecting 84 mm in front and room to work the levers. The heights above include the feet. Print this booklet on A4 at 100%. Check the 50 mm scale on each map.
#note[*Awaiting the first physical build.* The figures are CAD renderings. All test results so far come from software. Record physical trials on page 10.]
#text(size: 9pt, fill: teal)[#link(repo)[github.com/OthmaneBlial/GateMill]  /  Source files, STL models and test reports]
#pagebreak()

#title("01   /   MATERIALS", "Pick one column")
Use the quantities for one complete build. Reuse matching parts between trials. Keep the bars sorted by file name. Dimensions are in millimetres throughout.
#quantities("bom")
#v(1mm)
#quantities("hardware")
#text(size: 9pt)[Also have callipers, a square, drivers, spanners, files, contrasting paint and gap-filling adhesive suitable for the axle and printed hubs. The stock lengths include the end fixings.]
#pagebreak()

#title("02   /   FRAME AND SHAFT", "Set the crank phase")
#photo("drive", "Crank H and cam E pointing down. Collars J0 and J1 sit inside base F.")
#sub[Prepare the parts]
Import each STL at 1 unit = 1 mm in its supplied orientation. A deck occupies 182 × 168 mm. The virtual slicing trial used a 220 × 220 mm bed, a 0.4 mm nozzle, 0.2 mm layers and three perimeters. Check a single bar, carriage, collar and deck before printing all copies. Clear burrs and inspect the roofs of the 8.6 mm square bearing openings in F.
#sub[Align the shaft before bonding]
+ Stand at the crank. The front is −Y, right is +X and up is +Z. Feed the 8 × 220 round axle through the front bearing, J0, E, J1 and the rear bearing, in that order.
+ Leave 46 mm projecting in front of F and 6 mm behind it. The axle end sits flush with the outer face of the crank hub. Centre E between bearings. Leave a 0.5 mm axial gap between each collar and the adjacent bearing.
+ Point the flat of E and the arm of H straight down. The grip projects out towards you. Mark the alignment. Centre and bond H, J0, E and J1 to the shaft. Keep the bearings free of adhesive. Allow a full cure, then check a complete turn.
#sub[Add the four corner rods]
Fit an M5 washer and nut below each corner. Set the projection below the base to 8 mm, including the fasteners. The four foot cups open upwards around the nuts. Keep them removable until the stack is tight.
#note[*Alignment check.* Measured from the centre of F, the two inner collars sit at −65.5 and +65.5 mm. The cam faces sit at −8 and +8 mm. Neither collar should rub the frame as the shaft turns.]
#pagebreak()

#title("03   /   DECK ASSEMBLY", "Match the teeth to the map")
#grid(columns: (1.3fr, 1fr), gutter: 5mm,
  [#photo("plate", "Exploded input deck D2 with guide, keepers, lever and three bars.")
   #text(size: 8pt)[D2 in the four-bit machine. R2.1 and R2.0 carry the two possible states. R2.2 displays S0.]],
  [#sub[Seat the carriage]
   Support D at the corners, posts up. Put G between the stops, slots up, fork next to the pivot tab. On the top deck use the cap with its fixed guide, windows pointing to the positive end.
   #sub[Fit four keepers]
   Point the long toes of K inward over G. Use M3 × 20 screws from above, washers on both sides and nuts below, all within 7 mm OD. Allow 0.4 mm above the carriage.])
#v(4mm)
#grid(columns: (1fr, 1fr), gutter: 6mm,
  [#sub[Engage the short end]
   Put a 0.6 mm washer on the tab, then slip L into the fork. Fit the M4 × 25 pivot from above. Put a second washer under the head and a third under the frame, then a locknut. Use 9 mm OD maximum. Adjust the drag so the carriage holds its stop during a turn.
   #sub[Label the two stops]
   At the lever side, push the wide grip towards the frame for *0*. Pull it out for *1*. The carriage moves the other way by 10 mm. Return it to 0.],
  [#photo("fork", "Lever at zero with the short end inside the fork.")
   #text(size: 8pt)[At zero the wide grip on the right points inward. Leave the cap without a lever.]])
#sub[Insert the bars]
Face the opposite end from the lever. Slots run left to right in the order *1, 0, 2*. Leave blank slots empty. Slide each bar in from above, beam down and teeth up. The shoe with the small step at the top faces you. Lift each bar by 23 mm and check that it drops without help.
#note[*Fit check.* Each bar is 8 mm thick and 120 mm long. Its slot is 8.6 mm wide and the end walls are 120.6 mm apart. Remove first-layer lips before adjusting dimensions.]
#pagebreak()

#title("04   /   FINAL ASSEMBLY", "Stack and read the machine")
#grid(columns: (1fr, 1fr), gutter: 6mm,
  [#photo("flag", "The left stripe is below its tick, the right stripe above.")
   #text(size: 8pt)[Low on the left. High on the right.]],
  [#sub[Paint the indicators]
   Mark only the bars labelled S on the map. Darken the stepped end face, then paint the recessed 4 mm stripe a bright colour. Fill the engraved ticks and numerals on G. Avoid the sliding faces. A rise of 10 mm brings the stripe centre to the tick.])
#sub[Start at the bottom of the map]
Park the crank down. Set the levers to 0. Lower each completed deck over the four rods. Let the towers below come through its opening. The 40 mm posts touch the next frame directly. On even levels the pivot belongs at the left, steps to the right (+X). On odd levels the pivot belongs at the front, steps to the back (+Y). Turn the entire deck.

Check for 1 mm at the parked cam and 0.8 mm under the next bar at each active tooth. Square the columns, fit the upper M5 washers and nuts, then tighten diagonally in small steps. Recheck free movement. Secure the foot cups. Support the stack on a level surface.
#v(4mm)
#grid(columns: (1fr, 1fr), gutter: 6mm,
  [#sub[SET · Grip down]
   Set A on the left, B at the front. Weights increase from 1 to 8, bottom to top on each face. For 7 + 5 pull out A0, A1, A2, B0 and B2. Push the rest in.
   #sub[READ · Grip up]
   Turn clockwise from the front through half a turn. Hold the flat. From the right, count the stripes above the ticks. The top left carries 16. The right column reads 8, 4, 2, 1 from top to bottom.
   #sub[RESET · Grip down]
   Complete the revolution. Wait for every stripe to return before moving a lever. Stop if anything binds.],
  [#photo("read", "S3 and S2 high. The other three indicators are low.")
   #text(size: 8pt)[Four-bit READ. S3 and S2 give 8 + 4 = 12. The two-gate chain has its window at the back.]])
#note[*Check lever drag.* Mark each stop. Watch the marks during a loaded turn. A loose pivot can let a selector drift even when the sum looks correct. Adjust the pivot and repeat if any mark shifts. Never switch inputs while the stack is raised.]
#pagebreak()

#set page(margin: 0mm, footer: none)
#let map-sheet(n, y, tip) = {
  let build = builds.at(n)
  place(top + left, image("../machines/" + build + "/plan.svg", width: 210mm, alt: names.at(n) + " placement map"))
  if n < 3 {
    let rows = data(build, "simulation")
    place(top + left, dx: 12mm, dy: y, block(width: 186mm)[
      #line(length: 100%, stroke: 0.7pt + rule)
      #v(2mm)
      #text(fill: orange, label[MAP  /  #names.at(n)   #h(1fr)   PAGE 0#(n + 6)])
      #grid(columns: (1fr, 1fr), gutter: 7mm,
        [#sub[First turns]
         #tip
         #v(2mm)
         #text(size: 8.5pt)[Expected values come from the compiled network. Record physical observations on page 10.]],
        [#v(3mm)
         #let inputs = if n == 1 { ("a", "b", "z") } else { ("a", "b") }
         #let heads = inputs.map(upper) + ("Expected", "Observed")
         #let result(x) = if n == 2 { ("00", "01", "10").at(int(x)) } else { x }
         #let body = rows.map(r => inputs.map(i => r.at(i)) + (result(r.network), " ")).flatten()
         #chart((1fr,) * inputs.len() + (2.4fr, 2.6fr), heads + body, pad: 2mm)])
      #v(4mm)
      #text(fill: teal, label[TEST NOTES   /   STROKE, RETURN AND BINDING])
      #for i in range(if n == 1 {2} else {5}) {
        v(8mm)
        line(length: 100%, stroke: 0.4pt + rule)
      }
    ])
  }
  pagebreak()
}
#map-sheet(0, 162mm, [Set A on the left and B at the front. Look from the right. Only 11 should raise S0. The idle bar R1.0 uses the same STL as the output. Leave R1.0 unpainted.

A high stripe should rise about 20.4 mm. Check a free return on every turn.])
#map-sheet(1, 185mm, [Set Z with the third lever on the left. Watch the AND result on D2. Either R2.0 (false) or R2.1 (true) should rise about 20.4 mm.

Read the last window from the back. Changing Z reverses the result. Expect 19.6 mm at a high S0. Try ten turns per setting.])
#map-sheet(2, 162mm, [Look from the right. The left flag is S1, the carry. The right flag is S0, the sum. A high flag should rise about 20.4 mm.

Alternate 11 and 00 for ten pairs. The carry must fall without help before changing to the next setting.])
#map-sheet(3, 0mm, [])

#set page(margin: paper, footer: foot)
#title("05   /   PHYSICAL TRIALS", "Record each turn")
#note[*Unfilled test form.* Use a new copy for each build. Record failures and interventions. Software output is only the reference for comparison.]
#v(2mm)
#for s in ("Build and commit", "Printer and material", "Profile and finishing") [
  #text(size: 9pt, weight: 600)[#s] #h(2mm) #box(width: 130mm, line(length: 100%, stroke: 0.4pt + rule))
  #v(1.7mm)
]
#sub[Four-bit targets]
#chart((1.1fr, 1fr, 1fr, 1.4fr, 2.4fr),
  ("Inputs", "A3…0", "B3…0", "S4…0", "Check",
   "0 + 0", "0000", "0000", "00000", "All down",
   "7 + 5", "0111", "0101", "01100", "Weights 8 and 4",
   "15 + 1", "1111", "0001", "10000", "Carry propagation",
   "15 + 15", "1111", "1111", "11110", "Maximum output",
   "14 + 15", "1110", "1111", "11101", "Off-centre load"))
#text(size: 9pt)[Repeat each setting ten times. Alternate 15 + 15 and 0 + 0 for ten more pairs. Note travel from rest, drift at the lever stops, any sticking and any need to help a bar return.]
#chart((1fr, 1.4fr, 1.45fr, 1.8fr, 1.4fr, 2.4fr), ("Turn", "Inputs", "Read", "Rise (mm)", "Reset", "Notes") + range(10).map(i => (str(i + 1), " ", " ", " ", " ", " ")).flatten(), pad: 3.2mm)
#sub[Cut-out labels · four bits]
#text(size: 9pt)[Mark the fixed columns near the controls and windows. Keep the labels off moving parts. Each input label gives the selector and its weight.]
#v(2mm)
#for bank in ("A", "B", "S") [
  #for i in range(if bank == "S" {5} else {4}) {
    box(width: 12mm, height: 7mm, stroke: 0.4pt + rule, fill: if bank == "S" {rgb("#ffebdc")} else {faint}, align(center + horizon, text(size: 7pt, weight: 700)[#bank#i · #calc.pow(2, i)]))
  }
  #h(4mm)
]
