# gera as partes pedidas em paralelo (até 6 por vez) e exporta: roda.sh "bilili zilu" "corpo pernas cauda cabeca"
export MMPX=${MMPX:-.6}; n=0; for g in $1; do for p in $2; do (timeout 58 node $g.mjs $p > l_${g}_$p.txt 2>&1 || echo "FALHOU $g $p") & n=$((n+1)); [ $((n%6)) = 0 ] && wait; done; done; wait
for g in $1; do node glb.mjs saida/$g glb/$g.glb $g & done; wait; grep -h "SOBREP\|rror\|coleira\|guizo" l_*.txt | cut -c1-150
