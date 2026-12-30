#define DF_NO_MAIN
#include "../forge-rl-campaign/distributedforge-v14-blind/engine.cpp"
World stress(int f,int seed){
 auto w=world(seed);
 for(int t=0;t<T;t++){
  auto&e=w[t];
  if(f==0){
   int k=(t/8+seed%2)%2;e.normal[k]=min(4,e.normal[k]+1);e.normal[1-k]=max(0,e.normal[1-k]-1);
   int phase=(t+seed%12)%12;if(phase<3)e.links={1,1};else if(phase<5)e.links={3,5};
  }else if(f==1){
   int k=(t/16+seed%2)%2;
   if((t%16)<7){e.links[k]=1;e.links[1-k]=7;if(t%3==0)e.urgent[1-k]=1;}
  }else if(f==2){
   int k=((seed%7+t/5+t/13)%2);
   if((t*7+seed%17)%17<5){e.normal[k]=4;e.normal[1-k]=max(0,e.normal[1-k]-1);e.urgent[k]=1;}
   if((t*5+seed%23)%23<2)e.links={1,1};
  }else{
   int k=(t/6+seed%2)%2;
   if(t%6<4){e.links[k]=1;e.links[1-k]=7;e.normal[1-k]=min(4,e.normal[1-k]+1);}
   if((t+seed%11)%11<3){e.urgent[0]=1;e.urgent[1]=1;}
  }
 }
 return w;
}
Table loadq(char const*p){ifstream f(p);int n;f>>n;if(n!=NSTATE)throw runtime_error("bad Q table");Table q(n);for(auto&v:q)for(auto&a:v)f>>a;if(!f)throw runtime_error("bad Q table");return q;}
int sw(World const&w,Table const&q,Table const&q2){State s;array<int,2> arr{};int outages=0,v=0;for(int t=0;t<T;t++){v+=service(s,w[t]).reward;int a=s.alloc;if(t<T-1){for(int k=0;k<2;k++)arr[k]=(3*arr[k])/4+w[t].normal[k]+2*w[t].urgent[k];outages=(3*outages)/4+int(countbits(w[t].links[0])<2||countbits(w[t].links[1])<2);if(outages>1)a=heuristic(s,3);else if(abs(arr[0]-arr[1])>=5)a=heuristic(s,2);else if(greedy(q,s)==greedy(q2,s))a=greedy(q,s);else a=mpc(s,8,12);}v+=choose(s,a);}return v;}
