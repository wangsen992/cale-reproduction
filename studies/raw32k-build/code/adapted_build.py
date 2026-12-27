"""Attempt 018: execute pinned driver with only the qualified 017 CUDA scan adapter."""
import sys, runpy
from pathlib import Path
import torch
from torch.overrides import TorchFunctionMode
import bf16_fast_engine as eng
orig=eng._get_delta_rule_fns
chunk,recur=orig(); counts={}; layouts={}; native_dn=eng.run_deltanet_vectorized; lengths=None
def observed_dn(*a,**kw):
    global lengths
    b,t=a[1].shape[:2]; mask=a[5]; prev=lengths
    lengths=[t]*b
    try:
        if b>1 and t>1 and mask is not None:
            assert tuple(mask.shape)==(b,t); valid=mask.bool(); lengths=valid.sum(-1).tolist(); assert torch.equal(valid,torch.arange(t,device=valid.device)[None,:]<valid.sum(-1)[:,None]), 'not right-padded'
        return native_dn(*a,**kw)
    finally:lengths=prev
class Scan(TorchFunctionMode):
    def __torch_function__(self,func,types,args=(),kwargs=None):
        kw=kwargs or {}; dim=kw.get('dim',args[1] if len(args)>1 else None)
        if func in (torch.Tensor.cumsum,torch.cumsum) and dim==3 and args[0].ndim==4:
            x=args[0]; b=x.shape[0]; counts[str(b)]=counts.get(str(b),0)+1
            if b>1:
                rows=[]; assert len(lengths)==b
                for i,t in enumerate(lengths):
                    c=max(1,(t+x.size(3)-1)//x.size(3)); assert c<=x.size(2)
                    k=f'{c}/{x.size(2)}';layouts[k]=layouts.get(k,0)+1
                    row=x[i:i+1]; parts=[func(row[:,:,:c].contiguous(),*args[1:],**kw)]
                    if c<x.size(2): parts.append(func(row[:,:,c:].contiguous(),*args[1:],**kw))
                    rows.append(torch.cat(parts,2) if len(parts)>1 else parts[0])
                return torch.cat(rows,0)
        return func(*args,**kw)
def variant(*a,**kw):
    with Scan():return chunk(*a,**kw)

eng._get_delta_rule_fns=lambda:(variant,recur);eng.run_deltanet_vectorized=observed_dn
driver=Path(sys.argv.pop(1)).resolve(); sys.argv[0]=str(driver);sys.path.insert(0,str(driver.parent));runpy.run_path(str(driver),run_name="__main__")
