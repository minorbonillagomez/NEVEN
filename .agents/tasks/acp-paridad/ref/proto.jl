using LinearAlgebra, Statistics, DelimitedFiles
d="F:/ANTIGRAVITY/2026/NEVEN/.agents/tasks/acp-paridad/ref/"
X=readdlm(d*"iris4.csv",',',Float64,skipstart=1); n,p=size(X)
mu=mean(X,dims=1); sdn=std(X,dims=1,corrected=false)
Z=(X.-mu)./sdn
R=cor(X)
E=eigen(Symmetric(R)); o=sortperm(E.values,rev=true); w=max.(E.values[o],0.0); V=E.vectors[:,o]
for j in 1:p; if V[1,j]<0; V[:,j].*=-1; end; end
S=Z*V
rd(n)=readdlm(d*n,',',Float64,skipstart=1)
cmp(k,v)=println(k," ",size(v)," maxabs ",maximum(abs.(rd("R_"*k*".csv").-v)))
cmp("t1",R);cmp("t2",cov(X));cmp("t4",vcat(V,w'));cmp("t5",S)
d2=vec(sum(Z.^2,dims=2)); cmp("t6",S.^2 ./d2)
cmp("t7",100/n.*S.^2 ./w')
cmp("t8",hcat(w,w/sum(w),cumsum(w/sum(w))))
vc=V.*sqrt.(w)'; cs=vc.^2; cmp("t9",cs); cmp("t10",cs.*100 ./sum(cs,dims=1))
nuevo=X[[1,51,101],:]; cmp("t11",((nuevo.-mu)./sdn)*V)