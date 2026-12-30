#define main older_main
#include "../genesis-adversarial-curriculum-v0/stress.cpp"
#undef main
#include <chrono>
struct Memory{array<int,2> arr{};int out=0;void update(Event const&e){for(int k=0;k<2;k++)arr[k]=(3*arr[k])/4+e.normal[k]+2*e.urgent[k];out=(3*out)/4+int(countbits(e.links[0])<2||countbits(e.links[1])<2);}int id()const{int d=arr[0]-arr[1];return min(2,out)*3+(d<=-5?0:d>=5?2:1);}};
int ident(State const&s,Memory const&m,bool hist){return hist?stateid(s)*9+m.id():stateid(s);}
Table readtable(char const* path,int want){ifstream f(path);int n=0;f>>n;if(n!=want)throw runtime_error("invalid size");Table q(n);for(auto&v:q)for(auto&a:v)f>>a;if(!f)throw runtime_error("read model");return q;}

struct Stats {int n=0;long long sum=0,ss=0;void add(int x){n++;sum+=x;ss+=static_cast<long long>(x)*x;}double lower()const{if(n<24)return -1e9;double mean=double(sum)/n;double var=max(0.0,(double(ss)-double(sum)*sum/n)/(n-1));return mean-2*sqrt(var/n);}};
struct Cell {array<array<Stats,2>,3> x;};
int roll(State s,World const&w,int t,int a,Table const&q){int v=choose(s,a);for(int j=1;j<=4&&t+j<T;j++){v+=service(s,w[t+j]).reward;if(j<4&&t+j<T-1)v+=choose(s,greedy(q,s));}return v;}
int pick(Cell const&x){double best=.5;int z=0;for(int a=1;a<=3;a++){auto v=min(x.x[a-1][0].lower(),x.x[a-1][1].lower());if(v>best){best=v;z=a;}}return z;}
void savepolicy(string path,vector<Cell> const&cells){ofstream o(path);o<<cells.size()<<"\n";int non=0;for(auto&c:cells){int a=pick(c);o<<a<<'\n';non+=a>0;}cerr<<"override contexts "<<non<<"/"<<cells.size()<<"\n";}
vector<int> readpolicy(char const*p,int n){ifstream f(p);int a;f>>a;if(a!=n)throw runtime_error("bad policy");vector<int> q(n);for(int&x:q){f>>x;if(x<0||x>3)throw runtime_error("bad action");}if(!f)throw runtime_error("invalid policy");return q;}
int residual(World const&w,Table const&q,vector<int> const&base,vector<int> const*hist,long long&override_count){
 State s;Memory m;int v=0;
 for(int t=0;t<T;t++){auto r=service(s,w[t]);m.update(w[t]);v+=r.reward;int a=s.alloc;if(t<T-1){int old=greedy(q,s);int x=hist?(*hist)[stateid(s)*9+m.id()]:0;if(!x)x=base[stateid(s)];a=x?x:old;override_count+=(a!=old);}v+=choose(s,a);}return v;
}
int main(int argc,char**argv){
 if(argc<2)return 2;string mode=argv[1];
 if(mode=="train"){
  if(argc!=6)return 2;int base=stoi(argv[2]);auto q=readtable(argv[3],NSTATE);vector<Cell>b(NSTATE),h(NSTATE*9);
  long long observations=0;
  for(int f=0;f<3;f++)for(int j=0;j<12000;j++){int seed=base+f*12000+j;auto w=stress(f,seed);State s;Memory m;
   for(int t=0;t<T;t++){service(s,w[t]);m.update(w[t]);if(t+1==T)break;int a0=greedy(q,s),v0=roll(s,w,t,a0,q),i=stateid(s),hi=i*9+m.id(),half=j%2;
    for(int a=1;a<=3;a++){int dv=roll(s,w,t,a,q)-v0;b[i].x[a-1][half].add(dv);h[hi].x[a-1][half].add(dv);}
    observations++;choose(s,a0);
   }
  }
  savepolicy(argv[4],b);savepolicy(argv[5],h);cerr<<"training observations "<<observations<<"\n";return 0;
 }
 if(mode=="eval"){
  if(argc!=8)return 2;auto q1=readtable(argv[2],NSTATE),q2=readtable(argv[3],NSTATE);
  auto b1=readpolicy(argv[4],NSTATE),h1=readpolicy(argv[5],NSTATE*9),b2=readpolicy(argv[6],NSTATE),h2=readpolicy(argv[7],NSTATE*9);
  cout<<"family,seed,c1,c2,c3,weight,expected,forecast,hyst,mpc4,mpc8,q1,q2,switch,a_base,a_hist,b_base,b_hist\n";
  array<long long,4> counts{};
  for(int bank=0;bank<2;bank++)for(int f=0;f<3;f++)for(int j=0;j<512;j++){int seed=3000000+100000*bank+10000*f+j;auto w=stress(f,seed);cout<<f<<','<<seed;for(int p=0;p<9;p++)cout<<','<<episode(w,p);cout<<','<<episode(w,9,&q1)<<','<<episode(w,9,&q2)<<','<<sw(w,q1,q2);cout<<','<<residual(w,q1,b1,nullptr,counts[0])<<','<<residual(w,q1,b1,&h1,counts[1])<<','<<residual(w,q2,b2,nullptr,counts[2])<<','<<residual(w,q2,b2,&h2,counts[3])<<'\n';}
  cerr<<"override counts ";for(auto v:counts)cerr<<v<<" ";cerr<<"\n";return 0;
 }
 return 2;
}
