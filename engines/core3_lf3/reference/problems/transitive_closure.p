fof(a0,axiom,(![X,Y]:(edge(X,Y)=>reach(X,Y)))).
fof(a1,axiom,(![X,Y,Z]:((reach(X,Y)&edge(Y,Z))=>reach(X,Z)))).
fof(a2,axiom,(edge(a,b))).
fof(a3,axiom,(edge(b,c))).
fof(a4,axiom,(edge(c,d))).
fof(goal,conjecture,(reach(a,d))).
