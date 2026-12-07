<?php
/**
 * Plugin Name: TOYYIE Squishy Planner R1 Preview (read-only)
 * Description: Administrator-only isolated visual and selection preview. Does not replace the production plugin or submit inquiries.
 * Version: 0.1.0
 * Requires at least: 6.0
 * Requires PHP: 7.4
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }
define( 'TOYYIE_R1_PREVIEW_URL', plugin_dir_url( __FILE__ ) );
require_once __DIR__ . '/includes/readonly-data.php';
final class Toyyie_R1_Preview {
    const ACTION = 'toyyie_sqpn_r1_view';
    const BLOCKED_ACTION = 'toyyie_sqpn_r1_disabled_submit';
    public static function init() {
        add_shortcode( 'toyyie_sqpn_r1_preview', array( __CLASS__, 'link' ) );
        add_action( 'admin_post_' . self::ACTION, array( __CLASS__, 'view' ) );
    }
    public static function link() {
        if ( ! current_user_can( 'manage_options' ) ) { return ''; }
        $url = wp_nonce_url( add_query_arg( 'action', self::ACTION, admin_url( 'admin-post.php' ) ), self::ACTION );
        return '<p><a href="' . esc_url( $url ) . '" target="_blank" rel="noopener noreferrer">Open TOYYIE R1 read-only preview</a> (administrator only)</p>';
    }
    public static function view() {
        if ( 'GET' !== ( $_SERVER['REQUEST_METHOD'] ?? '' ) || ! current_user_can( 'manage_options' ) ) { wp_die( 'Preview access denied.', '', array( 'response' => 403 ) ); }
        check_admin_referer( self::ACTION );
        nocache_headers();
        header( 'X-Robots-Tag: noindex, nofollow, noarchive', true );
        header( 'Referrer-Policy: no-referrer', true );
        header( 'X-Content-Type-Options: nosniff', true );
        header( "Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' https: data:; connect-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'", true );
        header( 'Content-Type: text/html; charset=UTF-8', true );
        self::render_document();
        exit;
    }
    // Separate rendering method also used by the offline fixture tests.
    public static function render_document() {
        $instance = 'toyyie-r1-preview-1';
        $image_base = TOYYIE_R1_PREVIEW_URL . 'assets/images/squishy/';
        $current_url = '#';
        $error_message = '';
        $success_payload = array();
        $enabled_products = Toyyie_R1_Readonly_Data::get_products();
        $product_count = count( $enabled_products );
        $pu_count = count( array_filter( $enabled_products, static function( $p ) { return 'pu' === ( $p['category'] ?? '' ); } ) );
        $standard_count = $product_count - $pu_count;
        $base = TOYYIE_R1_PREVIEW_URL;
        ?><!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive"><title>TOYYIE R1 Preview</title><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Josefin+Sans:wght@500;600;700&amp;family=Open+Sans:wght@400;500;600;700&amp;display=swap"><link rel="stylesheet" href="<?php echo esc_url( $base . 'assets/css/catalog.css' ); ?>"><style>body{margin:0}.r1-preview-notice{padding:8px 16px;background:#fff3c5;color:#382600;font:14px/1.5 system-ui;text-align:center}</style></head><body><div class="r1-preview-notice" role="status">R1 READ-ONLY PREVIEW · Administrator only · No inquiries, uploads, emails or conversion tracking. Final branding images pending.</div><?php
        include __DIR__ . '/templates/squishy-catalog.php';
        foreach ( array( 'catalog.js', 'photo-wheel.js', 'planner.js' ) as $script ) { echo '<script defer src="' . esc_url( $base . 'assets/js/' . $script ) . '"></script>'; }
        ?></body></html><?php
    }
    private static function find_unit_price( $product, $quantity ) {
        foreach ( (array) ( $product['price_tiers'] ?? array() ) as $tier ) {
            $min = isset( $tier['min'] ) ? (int) $tier['min'] : 0;
            $max = isset( $tier['max'] ) && '' !== $tier['max'] ? (int) $tier['max'] : PHP_INT_MAX;
            if ( $quantity >= $min && $quantity <= $max && isset( $tier['price'] ) && '' !== $tier['price'] && is_numeric( $tier['price'] ) && (float) $tier['price'] >= 0 ) { return (float) $tier['price']; }
        }
        return null;
    }
}
Toyyie_R1_Preview::init();
