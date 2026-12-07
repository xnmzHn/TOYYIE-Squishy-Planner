<?php
// Isolated tests: no WordPress hooks, options, or production data are touched.
require __DIR__ . '/../toyyie-squishy-planner-next/includes/class-toyyie-sqpn-hero-facts.php';
function same($expected, $actual, $label) {
    if ($expected !== $actual) { throw new RuntimeException($label . ': ' . json_encode($actual)); }
    echo "PASS $label\n";
}
function product($cat,$price,$enabled=1) { return ['category'=>$cat,'enabled'=>$enabled,'price_tiers'=>[['min'=>100,'max'=>499,'price'=>$price]]]; }
$resolver = static function ($product,$qty) {
    foreach ($product['price_tiers'] as $t) {
        if ($qty >= $t['min'] && ($t['max']==='' || $qty <= $t['max']) && is_numeric($t['price']) && (float)$t['price']>=0) return (float)$t['price'];
    }
    return null;
};
$products=[product('standard',4.1),product('standard',3.5),product('standard',1,0),product('pu',2.6),product('pu',''),product('pu',0)];
same(['standard'=>3.5,'pu'=>2.6],Toyyie_SQPN_Hero_Facts::minimum_prices($products,$resolver),'minimum enabled 100-pc tiers');
$products[1]['price_tiers'][0]['price']=5.0;
same(['standard'=>4.1,'pu'=>2.6],Toyyie_SQPN_Hero_Facts::minimum_prices($products,$resolver),'new price recomputes minimum');
same(['standard'=>null,'pu'=>null],Toyyie_SQPN_Hero_Facts::minimum_prices([product('standard',0),product('pu','')],$resolver),'no valid positive price');
$late=product('pu',1);$late['price_tiers'][0]['min']=500;
same(['standard'=>null,'pu'=>null],Toyyie_SQPN_Hero_Facts::minimum_prices([$late],$resolver),'no price from 500-pc band');
function band($lo,$hi,$min,$max) {return ['enabled'=>1,'schedule_role'=>'production_tier','qty_min'=>$lo,'qty_max'=>$hi,'min'=>$min,'max'=>$max,'unit'=>'calendar'];}
$config=['workflows'=>['light_customization'=>[band(100,1999,7,10),band(2000,4999,10,12),band(5000,'',15,20)]],'packaging'=>[['key'=>'transparent_opp_bag','enabled'=>1,'min'=>1,'max'=>2],['key'=>'custom_packaging','enabled'=>1,'min'=>10,'max'=>15]]];
$opp=[['min_qty'=>100,'max_qty'=>1999,'days'=>[7,10]],['min_qty'=>2000,'max_qty'=>4999,'days'=>[10,12]],['min_qty'=>5000,'max_qty'=>null,'days'=>[15,20]]];
$custom=[['min_qty'=>100,'max_qty'=>4999,'days'=>[10,15]],['min_qty'=>5000,'max_qty'=>null,'days'=>[15,20]]];
same($opp,Toyyie_SQPN_Hero_Facts::production_bands($config,'transparent_opp_bag'),'standard ranges');
same($custom,Toyyie_SQPN_Hero_Facts::production_bands($config,'custom_packaging'),'custom parallel max and contiguous merge');
$changed=$config;$changed['packaging'][1]['max']=16;
same([10,16],Toyyie_SQPN_Hero_Facts::production_bands($changed,'custom_packaging')[0]['days'],'changed packaging setting');
$disabled=$config;$disabled['packaging'][1]['enabled']=0;
same([],Toyyie_SQPN_Hero_Facts::production_bands($disabled,'custom_packaging'),'disabled packaging does not publish estimate');
$dupe=$config;$dupe['workflows']['light_customization'][]=band(100,1999,8,10);
same(2000,Toyyie_SQPN_Hero_Facts::production_bands($dupe,'transparent_opp_bag')[0]['min_qty'],'duplicate exact band is omitted');
$bad=$config;$bad['workflows']['light_customization'][0]['unit']='working';
same(2000,Toyyie_SQPN_Hero_Facts::production_bands($bad,'transparent_opp_bag')[0]['min_qty'],'unsupported day unit omitted');
