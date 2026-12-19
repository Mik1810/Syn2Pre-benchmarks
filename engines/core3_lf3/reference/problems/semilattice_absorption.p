fof(a0,axiom,(![X,Y]:m(X,Y)=m(Y,X))).
fof(a1,axiom,(![X,Y,Z]:m(m(X,Y),Z)=m(X,m(Y,Z)))).
fof(a2,axiom,(![X]:m(X,X)=X)).
fof(goal,conjecture,(![X,Y]:m(X,m(X,Y))=m(X,Y))).
