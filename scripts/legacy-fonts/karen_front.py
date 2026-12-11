import sys, re
L=open(sys.argv[1]).read().split('\n')[:-1]
t=' '.join(L[:3]); rest=L[3:]
assert rest[0].startswith('တၢ်ကတိၤလၢညါ ')
pre=rest[0][len('တၢ်ကတိၤလၢညါ '):]
S=[x.strip() for x in re.split(r'(?<=လီၤ\.)\s+', pre)]
assert len(S)==8, len(S)
S=[S[0], S[1]+' '+S[2]]+S[3:]        # English recital 2 is two sentences here
out=[t,'တၢ်ကတိၤလၢညါ']+S
i=1
while i<len(rest):
    if rest[i]=='ကရၢမိၢ်ပှၢ်အတၢ်အိၣ်ဖှိၣ်' and rest[i+1]=='တၢ်ဒုးသ့ၣ်ညါ':
        out.append(rest[i]+' '+rest[i+1]+' '+rest[i+2]); i+=3; continue
    out.append(rest[i]); i+=1
while out[-1] in L[:3]: out.pop()          # the title again on the back cover
open(sys.argv[2],'w').write('\n'.join(out)+'\n')
