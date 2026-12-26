import bpy, numpy as np, sys
a=sys.argv[sys.argv.index("--")+1:]; out,cols,w,h=a[0],int(a[1]),int(a[2]),int(a[3]); fs=a[4:]; rows=-(-len(fs)//cols)
can=np.ones((h*rows,w*cols,4),np.float32)
for i,f in enumerate(fs):
    im=bpy.data.images.load(f); im.scale(w,h); px=np.empty(w*h*4,np.float32); im.pixels.foreach_get(px)
    r=rows-1-i//cols; c=i%cols; can[r*h:(r+1)*h,c*w:(c+1)*w]=px.reshape(h,w,4)
im=bpy.data.images.new("s",w*cols,h*rows); im.pixels.foreach_set(can.ravel()); im.filepath_raw=out; im.file_format="PNG"; im.save()
