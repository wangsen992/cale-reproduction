"""Full-router/surviving-expert check for the target op, independent NumPy reference."""
import numpy as np
import mlx.core as mx
from mlx_qwen4_ops import HybridDenseRoutedMoEOp
mx.set_default_device(mx.gpu)
rng = np.random.default_rng(6403)
x, r, gu, down, sg, su, sd, a, b = [rng.normal(0, .4, sh).astype('float32') for sh in [(9,16),(7,16),(3,16,16),(3,16,8),(8,16),(8,16),(16,8),(4,16),(16,4)]]
idx = np.array([2,-1,0,-1,1,-1,-1], np.int32)
for dtype, tol in [(mx.float32,1e-4),(mx.bfloat16,2e-2)]:
    args = [mx.array(i).astype(dtype) for i in (x,r,gu,down,sg,su,sd,a,b)]
    z, router, g, d, hs, us, ds, aa, bb = [np.asarray(i.astype(mx.float32)) for i in args]
    op = HybridDenseRoutedMoEOp(*args[2:7],top_k=3,w0_A=args[7],w0_B=args[8],orig_to_local=mx.array(idx))
    ans = np.asarray(op(args[0],args[1]).astype(mx.float32))
    silu=lambda v:v/(1+np.exp(-v))
    gold=[]
    for row in z:
        logits=router@row; ids=np.argsort(-logits)[:3]; w=np.exp(logits[ids]-max(logits[ids])); w/=w.sum()
        out=ds@(silu(hs@row)*(us@row))+bb@(aa@row)
        for j,t in zip(ids,w):
            if idx[j]>=0:
                gate,up=np.split(g[idx[j]]@row,2); out+=t*(d[idx[j]]@(silu(gate)*up))
        gold.append(out)
    assert np.isfinite(ans).all()
    np.testing.assert_allclose(ans,gold,rtol=tol,atol=tol)
    print('PASS router',dtype,float(np.max(np.abs(ans-gold))),flush=True)
