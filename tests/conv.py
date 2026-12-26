import sys,glob,zipfile,io,csv
d=sys.argv[1];out=open(d+"/m5.csv","w");n=0;prev=0;gaps=0
for f in sorted(glob.glob(d+"/*.zip")):
    z=zipfile.ZipFile(f)
    for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
        if not r[0].isdigit(): continue
        t=int(r[0]); t=t//1000000 if t>10**14 else t//1000
        if t<=prev: continue
        if prev and t-prev>300: gaps+=1
        prev=t;n+=1;out.write(f"{t} {r[1]} {r[2]} {r[3]} {r[4]}\n")
print(n,"bars gaps",gaps)
