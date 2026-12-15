# Orientatie: (1) past een int64-grid in float64? (2) hoe dicht liggen verschillende CHNOPS-formules in één massabin?
import struct, math
M = {"C":12_000_000_000_000,"H":1_007_825_032_230,"N":14_003_074_004_430,"O":15_994_914_619_570,
     "P":30_973_761_998_420,"S":31_972_071_174_400}          # pico-Da (= 1e-12 Da); bronwaarden AME2020, 11 decimalen
print("2^53 =", 2**53)
for nm, unit in (("nano-Da",10**9),("pico-Da",10**12)):
    top = int(1159*unit); print(f"{nm}: 1159 Da -> {top:.3e}; ruimte tot 2^53 = {2**53/top:.1f}x; exact in float64: {float(top)==top}")
def f32_ulp(x): 
    b=struct.unpack('<I',struct.pack('<f',x))[0]; return struct.unpack('<f',struct.pack('<I',b+1))[0]-x
for m in (157.0, 500.0, 1159.0):
    u=f32_ulp(m); print(f"float32 bij {m:6.0f} Da: ulp={u:.3e} Da = {u/m*1e6:.4f} ppm (halve ulp {u/2/m*1e6:.4f} ppm)")
# één bin van 1 Da bij 500 Da; alle CcHhNnOoPpSs-combinaties, ongefilterd (geen valentie-/ringregel => bovengrens)
lo, hi = 500*10**12, 501*10**12
ms=[]
for c in range(0,42):
  for n in range(0,13):
    for o in range(0,17):
      for p in range(0,5):
        for s in range(0,6):
          base = c*M["C"]+n*M["N"]+o*M["O"]+p*M["P"]+s*M["S"]
          if base>hi: continue
          h0 = max(0, -(-(lo-base)//M["H"])); h=h0
          while base+h*M["H"]<hi:
              ms.append(base+h*M["H"]); h+=1
ms.sort(); gaps=[b-a for a,b in zip(ms,ms[1:])]
f32gap = f32_ulp(500.0)*10**12        # in pico-Da
print(f"\nformules in bin [500,501) Da: {len(ms):,}")
print(f"kleinste gap tussen verschillende formules: {min(gaps)/1e12:.3e} Da = {min(gaps)/1e12/500*1e6:.5f} ppm")
print(f"paren met gap < 1 float32-ulp (0,06 ppm): {sum(g<f32gap for g in gaps):,} van {len(gaps):,} = {sum(g<f32gap for g in gaps)/len(gaps):.2%}")
print(f"paren met gap < 1 ppm: {sum(g<5e-4*1e12 for g in gaps):,} = {sum(g<5e-4*1e12 for g in gaps)/len(gaps):.1%}")
