// Total Lagrangian P1 tetrahedra, lumped mass, symplectic Euler.
#include <cmath>
#include <vector>
#include <algorithm>
struct V {
 double x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(double k)const{return {x*k,y*k,z*k};}
};
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
extern "C" double solve(int n,int m,int frames,int steps,double dt,double damping,
 V* X,int* tet,V* grad,double* muV,double* lamV,double* invMass,V* input,V* output, const double* gap, const double* hand, double* reaction, double contactScale){
 std::vector<V> u(n),v(n),f(n);
 double minJ=1;
 for(int frame=1;frame<frames;frame++){
  for(int k=0;k<steps;k++){
   double s=(k+0.5)/steps;
   auto load=[&](int i){return input[3*(frame-1)+i]*(1-s)+input[3*frame+i]*s;};
   V acc=load(0),w=load(1),alpha=load(2);
   std::fill(f.begin(),f.end(),V{});
   for(int e=0;e<m;e++){
    int* t=tet+4*e; V* g=grad+4*e;
    V a{1,0,0},b{0,1,0},c{0,0,1};
    for(int j=0;j<4;j++){
     V d=u[t[j]];
     a=a+d*g[j].x;b=b+d*g[j].y;c=c+d*g[j].z;
    }
    V ca=cross(b,c),cb=cross(c,a),cc=cross(a,b);
    double J=dot(a,ca);
    if(!(J>0))return -1;
    minJ=std::min(J,minJ);
    double h=(lamV[e]*std::log(J)-muV[e])/J;
    a=a*muV[e]+ca*h;b=b*muV[e]+cb*h;c=c*muV[e]+cc*h;
    for(int j=0;j<4;j++)f[t[j]]=f[t[j]]-(a*g[j].x+b*g[j].y+c*g[j].z);
   }
   for(int i=0;i<n;i++)if(invMass[i]){
    if(hand && gap[i]<1){
     double depth=hand[frame-1]*(1-s)+hand[frame]*s-gap[i]-u[i].z;
     if(depth>0){
      double speed=(hand[frame]-hand[frame-1])/(dt*steps);
      double N=contactScale*std::max(0.,1350*depth+0.52*(speed-v[i].z));
      reaction[frame]+=N/steps;
      f[i].z+=N;
     }
    }
    V r=X[i]+u[i];
    V force=acc-cross(alpha,r)-cross(w,cross(w,r))-cross(w,v[i])*2;
    v[i]=v[i]+(force+f[i]*invMass[i]-v[i]*damping)*dt;
    #ifdef MIRROR_X
    if(X[i].x==0.)v[i].x=0.;
    #endif
    u[i]=u[i]+v[i]*dt;
   }
  }
  std::copy(u.begin(),u.end(),output+n*frame);
 }
 return minJ;
}
