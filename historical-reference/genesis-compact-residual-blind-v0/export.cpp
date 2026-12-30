#define main stress_main
#include "../genesis-adversarial-curriculum-v0/stress.cpp"
#undef main
struct Memory{array<int,2> arr{};int out=0;void update(Event const&e){for(int k=0;k<2;k++)arr[k]=(3*arr[k])/4+e.normal[k]+2*e.urgent[k];out=(3*out)/4+int(countbits(e.links[0])<2||countbits(e.links[1])<2);}int id()const{int d=arr[0]-arr[1];return min(2,out)*3+(d<=-5?0:d>=5?2:1);}};

vector<int> readpolicy(char const*p,int n){ifstream f(p);int a;f>>a;if(a!=n)throw runtime_error("bad policy");vector<int> q(n);for(int&x:q){f>>x;if(x<0||x>3)throw runtime_error("bad action");}if(!f)throw runtime_error("invalid policy");return q;}
int main(int argc,char**argv){
 if(argc!=7)return 2;auto q=loadq(argv[1]),q2=loadq(argv[2]);auto ab=readpolicy(argv[3],NSTATE),ah=readpolicy(argv[4],NSTATE*9),bb=readpolicy(argv[5],NSTATE),bh=readpolicy(argv[6],NSTATE*9);
 cout<<"seed,policy,t,action,reward,c0,c1,u0,u1,e0,e1,ue0,ue1,b0,b1,b2\n";
 for(int bank=0;bank<2;bank++)for(int f=0;f<3;f++)for(int j=0;j<512;j++){
  int seed=3000000+100000*bank+10000*f+j;auto w=stress(f,seed);
  for(int p=0;p<16;p++){
   State s;array<int,2> arr{};int outages=0;Memory m;
   for(int t=0;t<T;t++){
    auto r=service(s,w[t]);m.update(w[t]);int a=s.alloc;
    if(t<T-1){
     if(p<9)a=act(s,p,nullptr);
     else if(p<11)a=greedy(p==9?q:q2,s);
     else if(p==11){
      for(int k=0;k<2;k++)arr[k]=(3*arr[k])/4+w[t].normal[k]+w[t].urgent[k]*2;
      outages=(3*outages)/4+int(countbits(w[t].links[0])<2||countbits(w[t].links[1])<2);
      if(outages>1)a=heuristic(s,3);
      else if(abs(arr[0]-arr[1])>=5)a=heuristic(s,2);
      else if(greedy(q,s)==greedy(q2,s))a=greedy(q,s);
      else a=mpc(s,8,12);
     } else {bool first=p<14;auto &base=first?ab:bb;auto &hist=first?ah:bh;int i=stateid(s),x=(p%2)?hist[i*9+m.id()]:0;if(!x)x=base[i];a=x?x:greedy(first?q:q2,s);}
    }
    int cost=choose(s,a);
    cout<<seed<<','<<p<<','<<t<<','<<a<<','<<r.reward+cost<<','<<r.commits[0]<<','<<r.commits[1]<<','<<r.urgent[0]<<','<<r.urgent[1]<<','<<r.expired[0]<<','<<r.expired[1]<<','<<r.urgent_expired[0]<<','<<r.urgent_expired[1]<<','<<s.b[0]<<','<<s.b[1]<<','<<s.b[2]<<'\n';
   }
  }
 }
}
