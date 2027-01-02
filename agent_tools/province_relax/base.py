import numpy as np, csv
from PIL import Image
import os
M=os.path.dirname(os.path.abspath(__file__)).replace("\\","/")+"/../../map/"   # run from a working folder that holds the .npy and .pkl files
BASE=os.environ.get("RELAX_BASE",M)   # folder with the five map files to start from
def load():
    im=np.array(Image.open(BASE+"provinces.bmp").convert("RGB")).astype(np.int32)
    key=(im[...,0]<<16)|(im[...,1]<<8)|im[...,2]
    lut=np.full(1<<24,-1,np.int32); typ={};ter={}
    for r in csv.reader(open(BASE+"definition.csv",encoding="latin-1"),delimiter=";"):
        if len(r)<7 or not r[0].isdigit(): continue
        i=int(r[0]); lut[(int(r[1])<<16)|(int(r[2])<<8)|int(r[3])]=i; typ[i]=r[4]; ter[i]=r[6]
    return lut[key],typ,ter
