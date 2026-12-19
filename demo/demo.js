const $=s=>document.querySelector(s),fr=location.search!=='?en',L=(a,b)=>fr?a:b;
document.documentElement.lang=fr?'fr':'en';
const number=n=>Math.round(n).toLocaleString(fr?'fr-FR':'en-GB'),gbp=n=>number(n)+' £';
const market=$('#market'),start=$('#start'),end=$('#end');
function add(parent,tag,value){
 const node=document.createElement(tag);node.textContent=value;parent.append(node);return node;
}
function show({regions,products,segments}){
 $('#source').textContent=L('Démo sur données agrégées · Du 1er décembre 2009 au 9 décembre 2011 · Dernier mois incomplet','Aggregated demo · 1 December 2009 to 9 December 2011 · Partial final month');
 const months=[...new Set(regions.map(r=>r[0]))].sort();
 market.add(new Option(L('Tous les marchés','All markets'),''));
 for(const c of [...new Set(regions.map(r=>r[1]))].sort())market.add(new Option(c));
 for(const el of [start,end])for(const m of months)el.add(new Option(m));
 end.value=months.at(-1);
 const labels=L(['Marché','Début','Fin'],['Market','From','To']);
 document.querySelectorAll('label span').forEach((el,i)=>el.textContent=labels[i]);
 const titles=L(['Ventes mensuelles','Produits les plus vendus','Profils clients · K-Means'],['Monthly sales','Best-selling products','Customer profiles · K-Means']);
 document.querySelectorAll('h2').forEach((el,i)=>el.textContent=titles[i]);
 $('small').textContent=L('Top 5 mondial en unités · hors filtres','Top five by units · all dates and markets');
 for(const [name,units] of products){
   add($('#top'),'div',name+' · '+number(units));
   const bar=add($('#top'),'progress','');bar.max=+products[0][1];bar.value=+units;
 }
 $('#scope').textContent=L('5 878 clients identifiés, tous marchés et toutes périodes. Moyennes par client au 10 décembre 2011.','5,878 identified customers across all markets and dates. Averages per customer as of 10 December 2011.');
 const header=add($('table'),'tr','');
 for(const label of L(['Clients','Dernier achat','Factures','Dépense'],['Customers','Last order','Orders','Spend']))add(header,'th',label);
 for(const [size,days,orders,spend] of segments){
   const row=add($('table'),'tr','');
   for(const value of [number(size),days+L(' jours',' days'),Number(orders).toLocaleString(fr?'fr':'en'),gbp(spend)])add(row,'td',value);
 }
 function draw(){
   const period=months.filter(m=>m>=start.value&&m<=end.value);
   const byMonth=new Map(period.map(m=>[m,0]));
   let lines=0,orders=0,total=0;
   for(const [m,c,l,o,g] of regions){
     if(!byMonth.has(m)||(market.value&&market.value!==c))continue;
     lines+=+l;orders+=+o;total+=+g;byMonth.set(m,byMonth.get(m)+Number(g));
   }
   $('.cards').replaceChildren();
   const names=L(['Ventes brutes','Factures','Lignes de vente'],['Gross sales','Invoices','Sales lines']);
   [gbp(total),number(orders),number(lines)].forEach((value,i)=>add(add($('.cards'),'article',names[i]),'strong',value));
   $('#bars').replaceChildren();$('.axis').replaceChildren();
   for(const m of new Set([period[0],period.at(-1)]))add($('.axis'),'span',m);
   const peak=Math.max(...byMonth.values());
   for(const [m,value] of byMonth){
      const bar=add($('#bars'),'button','');
      bar.style.height=(peak?100*value/peak:0)+'%';
      bar.title=m+' · '+gbp(value);bar.setAttribute('aria-label',bar.title);
      bar.onfocus=bar.onclick=bar.onmouseenter=()=>{
        $('output').textContent=bar.title;
        for(const item of $('#bars').children)item.setAttribute('aria-pressed',String(item===bar));
      };
   }
   $('#bars').children[[...byMonth.values()].indexOf(peak)].onclick();
 }
 start.onchange=()=>{if(start.value>end.value)end.value=start.value;draw()};
 end.onchange=()=>{if(end.value<start.value)start.value=end.value;draw()};
 market.onchange=draw;draw();
}
fetch('results.json').then(r=>r.json()).then(show).catch(()=>$('#source').textContent=L('Données indisponibles','Data unavailable'));
