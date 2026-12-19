fof(a0,axiom,(![X,Y]:(edge(X,Y)=>r(X,Y)))).
fof(a1,axiom,(edge(c0,c1))).
fof(a2,axiom,(edge(c2,c3))).
fof(a3,axiom,(edge(c1,c2))).
fof(a4,axiom,(edge(c1,c0))).
fof(a5,axiom,(![X,Y,Z]:((r(X,Y)&edge(Y,Z))=>r(X,Z)))).
fof(goal,conjecture,(r(c0,c3))).
