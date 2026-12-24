/*  ============================================================
    Labeled Logic Program (LLP) in Prolog (SWI-Prolog friendly)
    ------------------------------------------------------------
    Goal: A single labeled logic program that can be "run" under
    different logical formalisms (temporal, modal, argumentation,
    probabilistic, provenance) by switching a PROFILE.

    - Facts:   fact(Label, Atom).
    - Rules:   rule(Label, Head, BodyLits).  See the three body forms below.
    - Derive:  prove(Profile, Atom, OutLabel).

    Labels are records:
      lab(Time, Space, World, Src, Arg, Prob, Res)

    Body forms: pos(A), naf(A), before(A,B).
    Use ground queries, range-restricted rules and stratified
    defaults. An attack or exception head targets the same atom
    as the conclusion it challenges. It cannot prove that atom.
    ============================================================ */


:- dynamic current_profile/1.
:- dynamic fact/2.
:- dynamic rule/3.

% ----------------------------
% Profiles (logic "views")
% ----------------------------

% Turn components on/off and choose policies.
profile(temp,  prof{use_time:true,  use_world:false, use_arg:false, use_prob:false}).
profile(modal, prof{use_time:false, use_world:true,  use_arg:false, use_prob:false}).
profile(arg,   prof{use_time:false, use_world:false, use_arg:true,  use_prob:false}).
profile(prob,  prof{use_time:false, use_world:false, use_arg:false, use_prob:true }).
profile(hybrid,prof{use_time:true,  use_world:true,  use_arg:true,  use_prob:true }).

set_profile(P) :-
    retractall(current_profile(_)),
    assertz(current_profile(P)).

% ----------------------------
% Label constructors/utilities
% ----------------------------

% Label layout: lab(Time, Space, World, Src, Arg, Prob, Res)
% - Time:  time(From,To) or none
% - Space: space(Name) or none
% - World: w(Name) or none
% - Src:   src(SourceId, Reliability0to1) or none
% - Arg:   arg(Role, Priority, SupportSet, AttackSet)
%          Role in {support, attack, exception, neutral}
% - Prob:  prob(Low,High) interval in [0,1]
% - Res:   res(Tokens) or none (resource or relevance marker)

label_none(lab(none, none, none, none, arg(neutral,0,[],[]), prob(1.0,1.0), none)).

% ----------------------------
% Core proof with labels
% ----------------------------

/* prove(ProfileName, Atom, LabelOut)
   - tries to derive Atom with a computed label
   - avoids loops via a visited set
*/
prove(ProfileName, Atom, LabelOut) :-
    profile(ProfileName, Prof),
    prove_(Prof, Atom, [], LabelOut).

% Find a supporting derivation. Check rivals for this very
% instance before returning it, regardless of clause order.
prove_(Prof, Atom, Seen, Out) :-
    \+ memberchk(Atom, Seen),
    candidate(Prof, Atom, [Atom|Seen], positive, Candidate),
    ( Prof.use_arg == true
    -> \+ blocked(Prof, Atom, [Atom|Seen], Candidate)
    ;  true
    ),
    Out = Candidate.

kind(positive, lab(_,_,_,_,arg(neutral,_,_,_),_,_)).
kind(positive, lab(_,_,_,_,arg(support,_,_,_),_,_)).
kind(opposing, lab(_,_,_,_,arg(Role,_,_,_),_,_)) :- opposing_role(Role).
opposing_role(attack).
opposing_role(exception).

% A raw candidate has a proved body but has not yet been
% compared with other candidates for its head.
candidate(Prof, Atom, _, Kind, Label) :-
    fact(L, Atom), kind(Kind,L),
    apply_profile(Prof, L, Label).
candidate(Prof, Atom, Path, Kind, Label) :-
    rule(L, Atom, Body), kind(Kind,L),
    prove_body(Prof, Body, Path, Labels),
    combine_labels(Prof, L, Labels, Merged),
    apply_profile(Prof, Merged, Label).

% Same-head opposition must be independently derivable.
% Priority >= 1 is active. A tie withholds support.
blocked(Prof, Atom, Path, Support) :-
    Support = lab(T,S,W,_,arg(_,P,_,_),_,_),
    candidate(Prof, Atom, Path, opposing, Rival),
    Rival = lab(U,V,Z,_,arg(_,Q,_,_),_,_),
    Q >= 1, Q >= P,
    space_combine(S,V,_),
    world_combine(W,Z,_),
    time_combine(T,U,_).

% Inactive time and world fields are already projected to none.
% A counterargument need not share the support's probability.
prove_body(_, [], _, []).
prove_body(Prof, [pos(A)|Rest], Path, [L|Ls]) :-
    prove_(Prof, A, Path, L),
    prove_body(Prof, Rest, Path, Ls).
prove_body(Prof, [naf(A)|Rest], Path, [L|Ls]) :-
    ground(A),
    \+ prove_(Prof, A, Path, _),
    label_for_naf(Prof, A, L),
    prove_body(Prof, Rest, Path, Ls).
prove_body(Prof, [before(A,B)|Rest], Path, [L|Ls]) :-
    prove_(Prof, A, Path, LA),
    prove_(Prof, B, Path, LB),
    ordered_pair(Prof, LA, LB, L),
    prove_body(Prof, Rest, Path, Ls).

% Strict precedence requires known, valid closed intervals.
% The result is anchored at B. Merge all other dimensions
% without intersecting the two deliberately disjoint times.
ordered_pair(Prof, LA, LB, L) :-
    LA = lab(T,S,W,C,A,P,R),
    ( Prof.use_time == true
    -> T = time(L1,H1),
       LB = lab(time(L2,H2),_,_,_,_,_,_),
       L1 =< H1, H1 < L2, L2 =< H2
    ;  true
    ),
    combine2(Prof, LB, lab(none,S,W,C,A,P,R), L).

label_for_naf(_, _, lab(none,none,none,src(naf,0.6),
                        arg(neutral,0,[],[]),prob(0.4,0.6),none)).

% Each merge checks the current accumulator, starting with
% the rule. Any empty intersection rejects this combination.
combine_labels(_, Acc, [], Acc).
combine_labels(Prof, Acc, [L|Ls], Out) :-
    combine2(Prof, L, Acc, Next),
    combine_labels(Prof, Next, Ls, Out).

% combine2: combine one premise label into accumulator
combine2(Prof, Lp, Acc, Out) :-
    Acc = lab(Ta,Sa,Wa,SrcA,ArgA,ProbA,ResA),
    Lp  = lab(Tp,Sp,Wp,SrcP,ArgP,ProbP,ResP),

    % Time propagation: intersect intervals when active
    ( Prof.use_time == true
    -> time_combine(Ta,Tp,Tout)
    ;  Tout = Ta
    ),

    % Space/world: keep if consistent
    space_combine(Sa,Sp,Sout),
    ( Prof.use_world == true
    -> world_combine(Wa,Wp,Wout)
    ;  Wout = Wa
    ),

    % Provenance: multiply reliabilities, retain both source IDs
    src_combine(SrcA, SrcP, SrcOut),

    % Argumentation metadata: merge supports/attacks; keep max priority
    arg_combine(ArgA, ArgP, ArgOut),

    % Probability: intersect intervals if prob profile active, else keep
    ( Prof.use_prob == true
    -> prob_combine(ProbA, ProbP, ProbOut)
    ;  ProbOut = ProbA
    ),

    % Resource: sum tokens if present
    res_combine(ResA, ResP, ResOut),

    Out = lab(Tout,Sout,Wout,SrcOut,ArgOut,ProbOut,ResOut).

time_combine(none, X, X) :- !.
time_combine(X, none, X) :- !.
time_combine(time(F1,T1), time(F2,T2), time(F,T)) :-
    F is max(F1,F2),
    T is min(T1,T2),
    F =< T.

space_combine(none, X, X) :- !.
space_combine(X, none, X) :- !.
space_combine(space(A), space(A), space(A)).

world_combine(none, X, X) :- !.
world_combine(X, none, X) :- !.
world_combine(w(A), w(A), w(A)).

src_combine(none, X, X) :- !.
src_combine(X, none, X) :- !.
src_combine(src(Id1,R1), src(Id2,R2), src(ids([Id1,Id2]), R)) :-
    R is R1*R2.

arg_combine(arg(Role1,P1,S1,A1), arg(Role2,P2,S2,A2), arg(Role,P,S,A)) :-
    % role: if any is exception/attack, keep the "stronger" role marker
    role_merge(Role1, Role2, Role),
    P is max(P1,P2),
    append(S1,S2,S0), sort(S0,S),
    append(A1,A2,A0), sort(A0,A).

role_merge(exception, _, exception) :- !.
role_merge(_, exception, exception) :- !.
role_merge(attack, _, attack) :- !.
role_merge(_, attack, attack) :- !.
role_merge(support, support, support) :- !.
role_merge(R1, R2, R) :-
    % fallback
    (R1 \= neutral -> R = R1 ; R = R2).

prob_combine(prob(L1,H1), prob(L2,H2), prob(L,H)) :-
    L is max(L1,L2),
    H is min(H1,H2),
    L =< H.

res_combine(none, X, X) :- !.
res_combine(X, none, X) :- !.
res_combine(res(A), res(B), res(C)) :- C is A+B.

% ----------------------------
% Profile application (projection)
% ----------------------------

/* apply_profile(Prof, LabelIn, LabelOut)
   - you can "project away" inactive dimensions to keep explanations clean
*/
apply_profile(Prof, lab(T,S,W,Src,Arg,Prob,Res), lab(T2,S2,W2,Src,Arg,Prob2,Res2)) :-
    (Prof.use_time  == true -> T2=T ; T2=none),
    S2=S, % keep space always for now
    (Prof.use_world == true -> W2=W ; W2=none),
    (Prof.use_prob  == true -> Prob2=Prob ; Prob2=prob(1.0,1.0)),
    Res2=Res.


explain(Profile, Atom, explanation{atom:Atom,profile:Profile,label:L}) :-
    prove(Profile, Atom, L).


% Audit driver. Explicit opposing propositions are distinct from missing proof.
:- use_module(library(lists)).
:- use_module(library(http/json)).
:- discontiguous fact/2, rule/3.
proof(A,L) :- (once(prove(hybrid,A,T)) -> term_string(T,L) ; L = null).
status(null,null,unknown) :- !.
status(null,_,refuted) :- !.
status(_,null,supported) :- !.
status(_,_,conflict).
audit(I,_{id:I,status:S,support:P,opposition:N}) :-
    query(I,Scope,Day,Sign,Key),
    (Sign == yes -> Other=no ; Other=yes),
    proof(prop(Scope,Day,Sign,Key),P),
    proof(prop(Scope,Day,Other,Key),N),
    status(P,N,S).
run_validation :-
    findall(Row,(query(I,_,_,_,_),audit(I,Row)),Rows),
    json_write_dict(current_output,Rows,[width(0)]), nl.
:- initialization(run_validation,main).

query(1,hse_cs_doctor_sci,20270101,yes,core_a_or_astar_main_talk_required).
query(2,hse_cs_candidate_r2,20270101,yes,core_a_or_astar_main_talk_required).
query(3,hse_cs_candidate_r3,20270101,yes,core_a_or_astar_main_talk_required).
fact(lab(time(20270101,20270101),space(hse_cs_doctor_sci),w(actual),src(s1,1.0),arg(support,1,[s1],[]),prob(1.0,1.0),res(1)),prop(hse_cs_doctor_sci,20270101,yes,eligible_with_zero_talks)).
rule(lab(time(20270101,20270101),space(hse_cs_doctor_sci),w(actual),src(s2,1.0),arg(support,1,[s2],[]),prob(1.0,1.0),res(1)),prop(hse_cs_doctor_sci,20270101,no,core_a_or_astar_main_talk_required),[pos(prop(hse_cs_doctor_sci,20270101,yes,eligible_with_zero_talks))]).
fact(lab(time(20270101,20270101),space(hse_cs_candidate_r2),w(actual),src(s3,1.0),arg(support,1,[s3],[]),prob(1.0,1.0),res(1)),prop(hse_cs_candidate_r2,20270101,yes,core_a_or_astar_main_talk_required)).
fact(lab(time(20270101,20270101),space(hse_cs_candidate_r3),w(actual),src(s4,1.0),arg(support,1,[s4],[]),prob(1.0,1.0),res(1)),prop(hse_cs_candidate_r3,20270101,yes,core_a_or_astar_main_talk_required)).
