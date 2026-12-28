// Position-based cloth for skin-tight and loose garments. Every vertex follows its skinned position within a
// reach limit and is kept outside its own patch of body, so cloth pinched in a deep bend cannot be crushed.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
typedef float F;
static void*rd(FILE*f,size_t n){void*p=malloc(n+16);if(fread(p,1,n,f)!=n){fprintf(stderr,"short read\n");exit(1);}return p;}
static float hsh(int x,int y,int z){unsigned h=x*374761393u+y*668265263u+z*2147483647u;h=(h^(h>>13))*1274126177u;return ((h^(h>>16))&0xffff)/32767.5f-1.f;}
static float sm(float t){return t*t*(3-2*t);}
static float noise(float x,float y,float z){int i=floorf(x),j=floorf(y),k=floorf(z);float a=sm(x-i),b=sm(y-j),c=sm(z-k),r=0;for(int n=0;n<8;n++){int p=n&1,q=n>>1&1,s=n>>2;r+=hsh(i+p,j+q,k+s)*(p?a:1-a)*(q?b:1-b)*(s?c:1-c);}return r;}
int main(int c_,char**v_){
 FILE*f=fopen(v_[1],"rb");int h[8];if(fread(h,4,8,f)!=8)return 1;int nf=h[0],nv=h[1],nb=h[2],K=h[3],nc=h[4],nq=h[5],ncap=h[6],sub=h[7];
 F par[8];if(fread(par,4,8,f)!=8)return 1;                 // gravity, wind, damping, follow, flutter freq, -, -, -
 F*X=rd(f,4l*nf*nv*3),*Bp=rd(f,4l*nf*nb*3),*Bn=rd(f,4l*nf*nb*3);int*cand=rd(f,4l*nv*K);F*off=rd(f,4l*nv),*reach=rd(f,4l*nv);
 int*ci=rd(f,8l*nc);F*cr=rd(f,4l*nc),*ks=rd(f,4l*nc),*kc=rd(f,4l*nc);int*q=rd(f,16l*nq);F*cap=rd(f,4l*nf*(ncap?ncap:1)*8),*wd=rd(f,4l*nf*3);fclose(f);
 F*x=malloc(12l*nv),*p=malloc(12l*nv),*v=calloc(3l*nv,4),*N=malloc(12l*nv),*A=malloc(24l*nv),*B=malloc(24l*nv),*O=malloc(12l*nf*nv);
 memcpy(x,X,12l*nv);float dt=1.f/(24*sub);
 for(int fr=0;fr<nf;fr++){int f0=fr?fr-1:0;
  // local collision planes at both ends of the frame
  for(int e=0;e<2;e++){F*P=e?B:A;int g=e?fr:f0;F*bp=Bp+3l*g*nb,*bn=Bn+3l*g*nb,*tx=X+3l*g*nv;
   #pragma omp parallel for schedule(dynamic,256)
   for(int i=0;i<nv;i++){float y[3];for(int a=0;a<3;a++)y[a]=.5f*x[3*i+a]+.5f*tx[3*i+a];float bd[4]={1e9,1e9,1e9,1e9};int bi[4]={0,0,0,0};
    for(int k=0;k<K;k++){int j=cand[i*K+k];if(j<0)break;float d=0;for(int a=0;a<3;a++){float t=y[a]-bp[3*j+a];d+=t*t;}
     for(int m=0;m<4;m++)if(d<bd[m]){for(int l=3;l>m;l--)bd[l]=bd[l-1],bi[l]=bi[l-1];bd[m]=d;bi[m]=j;break;}}
    float w=0,c[3]={0},n[3]={0};for(int m=0;m<4;m++){if(bd[m]>1e8)continue;float u=1/(bd[m]+4e-5f);w+=u;for(int a=0;a<3;a++)c[a]+=u*bp[3*bi[m]+a],n[a]+=u*bn[3*bi[m]+a];}
    float l=sqrtf(n[0]*n[0]+n[1]*n[1]+n[2]*n[2])+1e-9f;for(int a=0;a<3;a++)P[6*i+a]=c[a]/w,P[6*i+3+a]=n[a]/l;}}
  for(int s=0;s<sub;s++){float u=(s+1.f)/sub,tm=(fr+u)/24.f;
   memset(N,0,12l*nv);for(int k=0;k<nq;k++){int*g=q+4*k;float e1[3],e2[3],n[3];for(int a=0;a<3;a++)e1[a]=x[3*g[2]+a]-x[3*g[0]+a],e2[a]=x[3*g[3]+a]-x[3*g[1]+a];
     n[0]=e1[1]*e2[2]-e1[2]*e2[1];n[1]=e1[2]*e2[0]-e1[0]*e2[2];n[2]=e1[0]*e2[1]-e1[1]*e2[0];for(int m=0;m<4;m++)for(int a=0;a<3;a++)N[3*g[m]+a]+=n[a];}
   F*w0=wd+3*f0,*w1=wd+3*fr;float W[3];for(int a=0;a<3;a++)W[a]=w0[a]*(1-u)+w1[a]*u;
   #pragma omp parallel for
   for(int i=0;i<nv;i++){float*n=N+3*i,l=sqrtf(n[0]*n[0]+n[1]*n[1]+n[2]*n[2])+1e-12f;for(int a=0;a<3;a++)n[a]/=l;
     float along=x[3*i]*W[0]+x[3*i+1]*W[1]+x[3*i+2]*W[2];float fl=noise(x[3*i]*9-W[0]*tm*2.2f,x[3*i+1]*9-W[1]*tm*2.2f,x[3*i+2]*9-tm*2.f)+.6f*noise(x[3*i]*21-W[0]*tm*4,x[3*i+1]*21-W[1]*tm*4,x[3*i+2]*21);(void)along;
     float dn=n[0]*W[0]+n[1]*W[1]+n[2]*W[2];float pr=par[1]*(dn*fabsf(dn)+.02f)+par[1]*par[4]*fl;   // pressure plus lift on the lee side
     for(int a=0;a<3;a++){float t0=X[3l*f0*nv+3*i+a],t1=X[3l*fr*nv+3*i+a],tv=fr?(t1-t0)*24:0;
       v[3*i+a]+=dt*(pr*n[a]-(a==2?par[0]:0));v[3*i+a]+=(tv-v[3*i+a])*fminf(1,par[2]*dt);p[3*i+a]=x[3*i+a]+dt*v[3*i+a];}}
   for(int it=0;it<4;it++){
    for(int k_=0;k_<nc;k_++){int k=(it&1)?nc-1-k_:k_;int a=ci[2*k],b=ci[2*k+1];float d[3],l=0;for(int m=0;m<3;m++){d[m]=p[3*b+m]-p[3*a+m];l+=d[m]*d[m];}l=sqrtf(l)+1e-9f;float e=(l-cr[k]),g=e>0?ks[k]:kc[k];if(g==0)continue;g*=.5f*e/l;for(int m=0;m<3;m++)p[3*a+m]+=g*d[m],p[3*b+m]-=g*d[m];}
    for(int i=0;i<nv;i++){float t[3],d[3],l=0;for(int a=0;a<3;a++){t[a]=X[3l*f0*nv+3*i+a]*(1-u)+X[3l*fr*nv+3*i+a]*u;d[a]=p[3*i+a]-t[a];l+=d[a]*d[a];}l=sqrtf(l)+1e-9f;
      float r=reach[i],g=l>r?r/l:1.f;g*=1-par[3]*.02f;for(int a=0;a<3;a++)p[3*i+a]=t[a]+d[a]*g;
      for(int c=0;c<ncap;c++){F*C0=cap+8l*(f0*ncap+c),*C1=cap+8l*(fr*ncap+c);float a_[3],ab[3],ap[3],L=0,D=0;for(int a=0;a<3;a++){a_[a]=C0[a]*(1-u)+C1[a]*u;float b_=C0[4+a]*(1-u)+C1[4+a]*u;ab[a]=b_-a_[a];ap[a]=p[3*i+a]-a_[a];L+=ab[a]*ab[a];D+=ab[a]*ap[a];}
        float s_=D/L;if(s_<.10f||s_>1.05f)continue;float R=C0[3]+(C0[7]-C0[3])*s_,z[3],m=0;for(int a=0;a<3;a++){z[a]=ap[a]-ab[a]*s_;m+=z[a]*z[a];}m=sqrtf(m)+1e-9f;if(m<R){float fade=fminf(1,(s_-.10f)/.12f);for(int a=0;a<3;a++)p[3*i+a]+=z[a]/m*(R-m)*fade;}}
      float c[3],n[3],D=0,l2=0;for(int a=0;a<3;a++){c[a]=A[6*i+a]*(1-u)+B[6*i+a]*u;n[a]=A[6*i+3+a]*(1-u)+B[6*i+3+a]*u;l2+=n[a]*n[a];}l2=sqrtf(l2)+1e-9f;for(int a=0;a<3;a++){n[a]/=l2;D+=(p[3*i+a]-c[a])*n[a];}
      if(D<off[i]){float g2=off[i]-D;if(g2>.04f)g2=.04f;for(int a=0;a<3;a++)p[3*i+a]+=g2*n[a];}}}
   for(int i=0;i<3*nv;i++){v[i]=(p[i]-x[i])/dt;x[i]=p[i];}
  }
  memcpy(O+3l*fr*nv,x,12l*nv);}
 f=fopen(v_[2],"wb");fwrite(O,1,12l*nf*nv,f);fclose(f);return 0;}
