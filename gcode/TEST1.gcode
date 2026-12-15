; TEST 1: slow 40 mm square, twice. MOTION ONLY.
; No heating, no extrusion, no Z (bed) moves.
G21              ; millimetres
G90              ; absolute positions
G28 X0 Y0        ; home X and Y only
G1 X110 Y110 F3000 ; go to bed centre
M400             ; wait until there
G4 P2000         ; pause 2 s
G1 X90 Y90 F1200 ; corner 1 (20 mm/s)
G1 X130 Y90 F1200
G1 X130 Y130 F1200
G1 X90 Y130 F1200
G1 X90 Y90 F1200
G1 X130 Y90 F1200
G1 X130 Y130 F1200
G1 X90 Y130 F1200
G1 X90 Y90 F1200
G1 X110 Y110 F3000 ; back to centre
M400
M84              ; motors off
