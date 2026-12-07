<?php
/** Read-only landing-page facts derived from the existing public planner configuration. */
final class Toyyie_SQPN_Hero_Facts {
    public static function minimum_prices( array $products, callable $unit_price ): array {
        $result = array( 'standard' => null, 'pu' => null );
        foreach ( $products as $product ) {
            if ( ! is_array( $product ) || empty( $product['enabled'] ) ) { continue; }
            $family = ( $product['category'] ?? '' ) === 'pu' ? 'pu' : 'standard';
            $price = $unit_price( $product, 100 );
            if ( ! is_numeric( $price ) || ! is_finite( (float) $price ) || (float) $price <= 0 ) { continue; }
            $price = (float) $price;
            $result[$family] = null === $result[$family] ? $price : min( $result[$family], $price );
        }
        return $result;
    }

    /** Return only ranges backed by unambiguous enabled calendar-day settings. */
    public static function production_bands( array $config, string $packaging_key ): array {
        $pack = array();
        foreach ( (array) ( $config['packaging'] ?? array() ) as $row ) {
            if ( ! is_array( $row ) || empty( $row['enabled'] ) || ( $row['key'] ?? '' ) !== $packaging_key ) { continue; }
            $pack[] = self::day_range( $row, true );
        }
        if ( 1 !== count( $pack ) || null === $pack[0] ) { return array(); }
        $result = array();
        foreach ( array( array( 100, 1999 ), array( 2000, 4999 ), array( 5000, null ) ) as $band ) {
            $matches = array();
            foreach ( (array) ( $config['workflows']['light_customization'] ?? array() ) as $row ) {
                if ( ! is_array( $row ) || empty( $row['enabled'] ) || ( $row['schedule_role'] ?? '' ) !== 'production_tier' ) { continue; }
                $min = $row['qty_min'] ?? null;
                $max = $row['qty_max'] ?? null;
                if ( ! is_numeric( $min ) || (float) $min !== (float) $band[0] ) { continue; }
                if ( null === $band[1] ? ( null !== $max && '' !== $max ) : ( ! is_numeric( $max ) || (float) $max !== (float) $band[1] ) ) { continue; }
                $matches[] = self::day_range( $row, false );
            }
            if ( 1 !== count( $matches ) || null === $matches[0] ) { continue; }
            $range = array( max( $matches[0][0], $pack[0][0] ), max( $matches[0][1], $pack[0][1] ) );
            $last = count( $result ) - 1;
            if ( $last >= 0 && null !== $result[$last]['max_qty'] && $result[$last]['max_qty'] + 1 === $band[0] && $result[$last]['days'] === $range ) {
                $result[$last]['max_qty'] = $band[1];
            } else {
                $result[] = array( 'min_qty' => $band[0], 'max_qty' => $band[1], 'days' => $range );
            }
        }
        return $result;
    }

    private static function day_range( array $row, bool $allow_zero ): ?array {
        if ( ( $row['unit'] ?? 'calendar' ) !== 'calendar' || ! is_numeric( $row['min'] ?? null ) || ! is_numeric( $row['max'] ?? null ) ) { return null; }
        $min = (float) $row['min']; $max = (float) $row['max'];
        if ( ! is_finite( $min ) || ! is_finite( $max ) || $min < ( $allow_zero ? 0 : 1 ) || $max < $min || floor( $min ) !== $min || floor( $max ) !== $max || $max > PHP_INT_MAX ) { return null; }
        return array( (int) $min, (int) $max );
    }
}
