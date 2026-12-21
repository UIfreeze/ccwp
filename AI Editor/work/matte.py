# Robust Video Matting -> alpha video (gray, lossless FFV1)
import sys, subprocess, numpy as np, onnxruntime as ort
src, dst = sys.argv[1], sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
W, H = 478, 850
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession("rvm.onnx", so)
rec = [np.zeros([1,1,1,1], np.float32)]*4
ds = np.array([0.5], np.float32)
dec = subprocess.Popen(["ffmpeg","-v","error","-i",src,"-f","rawvideo","-pix_fmt","rgb24","-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","gray","-s",f"{W}x{H}","-r","149/6","-i","-","-c:v","ffv1",dst], stdin=subprocess.PIPE)
n = 0
while n < limit:
    buf = dec.stdout.read(W*H*3)
    if len(buf) < W*H*3: break
    img = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32).transpose(2,0,1)[None]/255.
    fgr, pha, *rec = sess.run(None, {"src": img, "r1i": rec[0], "r2i": rec[1], "r3i": rec[2], "r4i": rec[3], "downsample_ratio": ds})
    enc.stdin.write((pha[0,0]*255).clip(0,255).astype(np.uint8).tobytes())
    n += 1
    if n % 200 == 0: print(dst, n, flush=True)
enc.stdin.close(); enc.wait(); dec.kill()
print("done", dst, n)
