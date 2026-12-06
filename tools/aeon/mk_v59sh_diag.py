import zlib,struct,sys,hashlib
import zopfli.zopfli as zz
src,dst,app_path,fix_info=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]=='1'
f=bytearray(open(src,'rb').read())
app=open(app_path,'rb').read()           # app descomprimida completa (con los 0x3800 sin comprimir)
end=struct.unpack_from('<I',f,0x2000C)[0]
d=zlib.decompressobj(-15); d.decompress(bytes(f[0x23880:end])); tail=bytes(f[end-6:end])
first_res=0x0FBBE8
assert bytes(f[0x20080:0x23880])==app[:0x3800]
comp=zz.compress(app[0x3800:],numiterations=5,blocksplitting=1,gzip_mode=0)[2:-4]
assert zlib.decompressobj(-15).decompress(comp)==app[0x3800:]
new_end=0x23880+len(comp)+6
assert new_end<=first_res
f[0x23880:first_res]=b'\0'*(first_res-0x23880)
f[0x23880:0x23880+len(comp)]=comp; f[0x23880+len(comp):new_end]=tail
dest=struct.unpack_from('<I',f,0x20004)[0]
struct.pack_into('<I',f,0x20008,dest+(new_end-0x20080)); struct.pack_into('<I',f,0x2000C,new_end)
if fix_info:
    i=f.find(b'\xbe\xad\xde',0x21180,0x21300); old=struct.unpack_from('<I',f,i+3)[0]
    assert old==end-0x20080, (hex(old),hex(end-0x20080))
    struct.pack_into('<I',f,i+3,new_end-0x20080)
def crc32msb(data):
    crc=0
    for b in data:
        crc^=b<<24
        for _ in range(8): crc=((crc<<1)^0x04C11DB7)&0xffffffff if crc&0x80000000 else (crc<<1)&0xffffffff
    return crc
# usar tabla para velocidad
T=[]
for i in range(256):
    c=i<<24
    for _ in range(8): c=((c<<1)^0x04C11DB7)&0xffffffff if c&0x80000000 else (c<<1)&0xffffffff
    T.append(c)
crc=0
for b in f[0x20080:new_end]: crc=((crc<<8)&0xffffffff)^T[((crc>>24)^b)&0xff]
struct.pack_into('<I',f,0x20014,crc)
open(dst,'wb').write(f)
print(dst.split('/')[-1],hashlib.sha256(f).hexdigest(),'fin',hex(new_end),'IMG_INFO',fix_info)
