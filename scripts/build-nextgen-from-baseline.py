#!/usr/bin/env python3
"""Reproducible builder for TOYYIE Squishy Planner Next R1.

This script is the tracked transformation definition. Input is the audited R1 clean-source
handoff ZIP; output is a second, standalone WordPress plugin. It never edits the source ZIP.
"""
from __future__ import annotations
import argparse, hashlib, json, re, shutil, zipfile
from pathlib import Path

SOURCE_PREFIX = "toyyie-squishy-planner-next/"
PLUGIN_DIR = "toyyie-squishy-planner-nextgen"
VERSION = "0.1.0"

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def need(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise RuntimeError(f"Missing source marker ({label}): {old[:90]!r}")
    return text.replace(old, new, 1)

def migration_php() -> str:
    return r'''<?php
if ( ! defined( 'ABSPATH' ) ) { exit; }

/** One-time, validated copy of legacy settings. Never calls legacy classes or writes legacy options. */
final class Toyyie_SQPN_NextGen_Migration {
    const STATE_OPTION = 'toyyie_sqpn_next_migration_state';
    private static $map = array(
        'toyyie_sqpn_products' => 'toyyie_sqpn_next_products',
        'toyyie_sqpn_workflows' => 'toyyie_sqpn_next_workflows',
        'toyyie_sqpn_packaging' => 'toyyie_sqpn_next_packaging',
        'toyyie_sqpn_logistics' => 'toyyie_sqpn_next_logistics',
        'toyyie_sqpn_home_images' => 'toyyie_sqpn_next_home_images',
        'toyyie_sqpn_product_names_version' => 'toyyie_sqpn_next_product_names_version',
        'toyyie_sqpn_production_tiers_version' => 'toyyie_sqpn_next_production_tiers_version',
        'toyyie_sqpn_packaging_timeline_version' => 'toyyie_sqpn_next_packaging_timeline_version',
    );
    private static $required = array(
        'toyyie_sqpn_products', 'toyyie_sqpn_workflows', 'toyyie_sqpn_packaging', 'toyyie_sqpn_logistics',
    );

    public static function maybe_migrate() {
        add_action( 'admin_notices', array( __CLASS__, 'admin_notice' ) );
        $state = get_option( self::STATE_OPTION, array() );
        if ( is_array( $state ) && in_array( $state['status'] ?? '', array( 'complete', 'no_legacy_source' ), true ) ) { return $state; }

        $copied = array(); $missing = array(); $missing_required = array(); $invalid = array(); $conflicts = array();
        $source_count = 0;
        foreach ( self::$map as $source_key => $target_key ) {
            $source = get_option( $source_key, null );
            if ( null === $source ) {
                $missing[] = $source_key;
                if ( in_array( $source_key, self::$required, true ) ) { $missing_required[] = $source_key; }
                continue;
            }
            $source_count++;
            $expects_array = in_array( $source_key, array(
                'toyyie_sqpn_products', 'toyyie_sqpn_workflows', 'toyyie_sqpn_packaging',
                'toyyie_sqpn_logistics', 'toyyie_sqpn_home_images',
            ), true );
            if ( ( $expects_array && ! is_array( $source ) ) || ( ! $expects_array && ! is_scalar( $source ) ) ||
                ( 'toyyie_sqpn_products' === $source_key && empty( $source ) ) ) {
                $invalid[] = $source_key;
                continue;
            }

            $target = get_option( $target_key, null );
            if ( null === $target ) {
                add_option( $target_key, $source, '', 'no' );
                $target = get_option( $target_key, null );
            }
            if ( $target !== $source ) {
                $conflicts[] = array(
                    'source' => $source_key, 'target' => $target_key,
                    'source_sha256' => hash( 'sha256', serialize( $source ) ),
                    'target_sha256' => hash( 'sha256', serialize( $target ) ),
                );
                continue;
            }
            $copied[$source_key] = array(
                'target' => $target_key,
                'sha256' => hash( 'sha256', serialize( $target ) ),
                'items' => is_array( $target ) ? count( $target ) : 1,
            );
        }

        if ( $source_count === 0 ) {
            $status = 'no_legacy_source';
        } elseif ( ! empty( $conflicts ) ) {
            $status = 'conflict';
        } elseif ( ! empty( $invalid ) ) {
            $status = 'invalid';
        } elseif ( ! empty( $missing_required ) ) {
            $status = 'incomplete';
        } else {
            $status = 'complete';
        }

        $result = array(
            'status' => $status,
            'source_plugin' => class_exists( 'Toyyie_Squishy_Planner_Next' ) ? 'legacy-plugin-active' : 'legacy-options',
            'copied' => $copied, 'missing' => $missing, 'invalid' => $invalid,
            'missing_required' => $missing_required, 'conflicts' => $conflicts,
            'source_count' => $source_count, 'updated_at' => current_time( 'mysql', true ), 'schema' => 1,
        );
        update_option( self::STATE_OPTION, $result, false );
        return $result;
    }

    public static function admin_notice() {
        if ( ! is_admin() || ! current_user_can( 'manage_options' ) ) { return; }
        $state = get_option( self::STATE_OPTION, array() );
        if ( ! is_array( $state ) || in_array( $state['status'] ?? '', array( 'complete', 'no_legacy_source' ), true ) ) { return; }
        echo '<div class="notice notice-error"><p><strong>TOYYIE Squishy Planner Next:</strong> settings migration is not complete (' .
            esc_html( $state['status'] ) . '). The new planner will not seed replacement defaults. Check that the legacy products, workflows, packaging and logistics settings exist and resolve any migration conflict before testing.</p></div>';
    }
}
'''

def legacy_history_php() -> str:
    return r'''<?php
if ( ! defined( 'ABSPATH' ) ) { exit; }

/** Read-only compatibility for 2.6.5/2.6.6 inquiry records after legacy plugin removal. */
final class Toyyie_SQPN_NextGen_Legacy_History {
    const CPT = 'toyyie_sqpn_inq';
    const UPLOAD_ROOT = 'toyyie-squishy-planner-next-inquiries';

    public static function init() {
        add_action( 'init', array( __CLASS__, 'register_fallback' ), 99 );
        add_action( 'add_meta_boxes', array( __CLASS__, 'add_box' ) );
        if ( ! class_exists( 'Toyyie_Squishy_Planner_Next' ) ) {
            add_action( 'admin_post_toyyie_sqpn_download', array( __CLASS__, 'download' ) );
        }
    }
    public static function register_fallback() {
        if ( post_type_exists( self::CPT ) ) { return; }
        register_post_type( self::CPT, array(
            'labels' => array( 'name' => '旧版规划器历史询盘', 'singular_name' => '旧版规划器历史询盘', 'menu_name' => '旧版历史询盘' ),
            'public' => false, 'publicly_queryable' => false, 'show_ui' => true,
            'show_in_menu' => 'edit.php?post_type=toyyie_sqpn_next_inq', 'show_in_rest' => false,
            'exclude_from_search' => true, 'supports' => array( 'title' ),
            'capability_type' => 'post', 'map_meta_cap' => true, 'rewrite' => false, 'query_var' => false,
        ) );
    }
    public static function add_box() {
        if ( class_exists( 'Toyyie_Squishy_Planner_Next' ) ) { return; }
        add_meta_box( 'toyyie-sqpn-nextgen-legacy-details', '旧版历史询盘（只读）', array( __CLASS__, 'render' ), self::CPT, 'normal', 'high' );
    }
    private static function value( $id, $key ) { return get_post_meta( $id, '_toyyie_sqpn_' . $key, true ); }
    private static function safe_path( $file ) {
        if ( ! is_array( $file ) || empty( $file['path'] ) || ! is_string( $file['path'] ) ) { return false; }
        $uploads = wp_get_upload_dir();
        $root = realpath( trailingslashit( $uploads['basedir'] ) . self::UPLOAD_ROOT );
        $path = realpath( $file['path'] );
        if ( false === $root || false === $path || ! is_file( $path ) || ! is_readable( $path ) ) { return false; }
        return 0 === strpos( wp_normalize_path( $path ), trailingslashit( wp_normalize_path( $root ) ) ) ? $path : false;
    }
    public static function render( $post ) {
        if ( ! current_user_can( 'edit_post', $post->ID ) ) { return; }
        $rows = array(
            '原始提交时间' => $post->post_date, '客户姓名' => self::value( $post->ID, 'contact_name' ),
            '客户邮箱' => self::value( $post->ID, 'contact_email' ), '公司名称' => self::value( $post->ID, 'company' ),
            'WhatsApp' => self::value( $post->ID, 'whatsapp' ), '目的国家' => self::value( $post->ID, 'country' ),
            '包装' => self::value( $post->ID, 'packaging' ), '运输方式' => self::value( $post->ID, 'shipping_method' ),
            '订单总数量' => self::value( $post->ID, 'planner_quantity' ), '项目要求' => self::value( $post->ID, 'project_notes' ),
        );
        echo '<p><strong>旧版原始记录，只读保留；不会按新价格重新计算。</strong></p><table class="widefat striped"><tbody>';
        foreach ( $rows as $label => $value ) {
            echo '<tr><th style="width:220px">' . esc_html( $label ) . '</th><td>' . nl2br( esc_html( is_scalar( $value ) && '' !== (string) $value ? (string) $value : '—' ) ) . '</td></tr>';
        }
        echo '</tbody></table><h3>原始产品明细</h3><pre>' . esc_html( wp_json_encode( self::value( $post->ID, 'selected_products' ), JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE ) ) . '</pre><h3>原始附件</h3><ul>';
        $files = self::value( $post->ID, 'files' );
        if ( ! is_array( $files ) || empty( $files ) ) { echo '<li>没有附件记录</li>'; }
        foreach ( (array) $files as $field => $file ) {
            if ( ! is_array( $file ) || ! self::safe_path( $file ) ) {
                echo '<li>' . esc_html( $file['original_name'] ?? $field ) . '（文件不存在或路径不安全）</li>'; continue;
            }
            $url = wp_nonce_url( admin_url( 'admin-post.php?action=toyyie_sqpn_download&inquiry=' . absint( $post->ID ) . '&file=' . rawurlencode( $field ) ), 'toyyie_sqpn_download_' . absint( $post->ID ) . '_' . $field );
            echo '<li><a class="button" href="' . esc_url( $url ) . '">' . esc_html( $file['original_name'] ?? $field ) . '</a></li>';
        }
        echo '</ul>';
    }
    public static function download() {
        $id = isset( $_GET['inquiry'] ) ? absint( $_GET['inquiry'] ) : 0;
        $field = isset( $_GET['file'] ) && is_string( $_GET['file'] ) ? sanitize_key( wp_unslash( $_GET['file'] ) ) : '';
        if ( ! $id || self::CPT !== get_post_type( $id ) || ! current_user_can( 'edit_post', $id ) ) { wp_die( 'Not allowed.', '', array( 'response' => 403 ) ); }
        check_admin_referer( 'toyyie_sqpn_download_' . $id . '_' . $field );
        $files = self::value( $id, 'files' ); $file = is_array( $files ) ? ( $files[$field] ?? null ) : null;
        $path = self::safe_path( $file );
        if ( ! $path || empty( $file['original_name'] ) ) { wp_die( 'File not found.', '', array( 'response' => 404 ) ); }
        nocache_headers(); header( 'X-Content-Type-Options: nosniff' ); header( 'Content-Type: application/octet-stream' );
        header( "Content-Disposition: attachment; filename*=UTF-8''" . rawurlencode( $file['original_name'] ) );
        header( 'Content-Length: ' . filesize( $path ) ); readfile( $path ); exit;
    }
}
'''

def transform_main(text: str) -> str:
    text = need(text, "Plugin Name: TOYYIE Squishy Planner", "Plugin Name: TOYYIE Squishy Planner Next", "plugin name")
    text = need(text, "$instance = 'toyyie-squishy-planner-' . self::$instance_count;", "$instance = 'toyyie-squishy-planner-nextgen-' . self::$instance_count;", "unique root id")
    text = need(text, "Version: 2.6.6", f"Version: {VERSION}", "plugin version")
    text = need(text, "    const VERSION = '2.6.6';", f"    const VERSION = '{VERSION}';", "runtime plugin version")
    text = need(text, "Description: TOYYIE ready-mold squishy catalog, surface logo printing order planner and SKU management tools.",
                "Description: Independent TOYYIE Squishy Planner replacement with R1 responsive hero, dynamic starting prices and delivery estimates.", "description")
    url_line = "if ( ! defined( 'TOYYIE_SQPN_NEXTGEN_URL' ) ) { define( 'TOYYIE_SQPN_NEXTGEN_URL', plugin_dir_url( __FILE__ ) ); }"
    text = need(text, url_line, url_line + "\nif ( ! defined( 'TOYYIE_SQPN_NEXTGEN_TEST_MODE' ) ) { define( 'TOYYIE_SQPN_NEXTGEN_TEST_MODE', true ); }", "test-mode constant")
    data_req = "require_once plugin_dir_path( __FILE__ ) . 'includes/class-toyyie-squishy-planner-data-next.php';"
    text = need(text, data_req, "require_once plugin_dir_path( __FILE__ ) . 'includes/class-toyyie-sqpn-nextgen-migration.php';\nToyyie_SQPN_NextGen_Migration::maybe_migrate();\n" + data_req, "migration include")
    data_init = "Toyyie_Squishy_Planner_NextGen_Data::init();"
    text = need(text, data_init, data_init + "\\nrequire_once plugin_dir_path( __FILE__ ) . 'includes/class-toyyie-sqpn-nextgen-legacy-history.php';\\nToyyie_SQPN_NextGen_Legacy_History::init();", "history include")
    text = text.replace("require_once plugin_dir_path( __FILE__ ) . 'includes/class-toyyie-sqpn-nextgen-legacy-inquiries.php';\\n", "")
    text = text.replace("Toyyie_SQPN_NextGen_Legacy_Inquiries::init();\\n", "")
    text = text.replace("        if ( Toyyie_SQPN_NextGen_Legacy_Inquiries::is_migrated( $post->ID ) ) { Toyyie_SQPN_NextGen_Legacy_Inquiries::render( $post ); return; }\\n", "")
    old_legacy_column = """        if ( Toyyie_SQPN_NextGen_Legacy_Inquiries::is_migrated( $post_id ) ) {
            if ( 'toyyie_sqpn_next_email' === $column ) { echo esc_html( Toyyie_SQPN_NextGen_Legacy_Inquiries::value( $post_id, 'contact_email' ) ); }
            if ( 'toyyie_sqpn_next_skus' === $column ) { echo esc_html( count( (array) Toyyie_SQPN_NextGen_Legacy_Inquiries::value( $post_id, 'selected_products' ) ) . ' 款（历史）' ); }
            if ( 'toyyie_sqpn_next_total' === $column ) { $qty = Toyyie_SQPN_NextGen_Legacy_Inquiries::value( $post_id, 'planner_quantity' ); echo esc_html( '' === $qty ? '—' : $qty . ' pcs（旧版交期数量）' ); }
            if ( 'toyyie_sqpn_next_destination' === $column ) { echo esc_html( Toyyie_SQPN_NextGen_Legacy_Inquiries::value( $post_id, 'country' ) ); }
            return;
        }
"""
    text = need(text, old_legacy_column, "", "remove duplicate legacy inquiry migration branch")
    text = need(text, "    const ACTION = 'toyyie_sqpn_next_submit_quote';",
                "    const ACTION = 'toyyie_sqpn_next_submit_quote';\n    const TEST_CPT = 'toyyie_sqpn_next_test_inq';\n    const TEST_MODE = true;", "test CPT constants")
    text = need(text, "    private static $instance_count = 0;",
                "    private static $instance_count = 0;\n\n    private static function active_cpt() { return self::TEST_MODE ? self::TEST_CPT : self::CPT; }", "active CPT")
    start = text.index("    public static function register_post_type() {")
    end = text.index("    public static function maybe_enqueue_assets()", start)
    register = r'''    private static function register_inquiry_type( $type, $name, $menu ) {
        register_post_type( $type, array(
            'labels' => array( 'name' => $name, 'singular_name' => $name, 'menu_name' => $name,
                'all_items' => '全部记录', 'view_item' => '查看记录', 'edit_item' => '查看记录',
                'search_items' => '搜索记录', 'not_found' => '没有找到记录' ),
            'public' => false, 'publicly_queryable' => false, 'show_ui' => true,
            'show_in_menu' => $menu, 'show_in_rest' => false, 'exclude_from_search' => true,
            'menu_icon' => 'dashicons-screenoptions', 'supports' => array( 'title' ),
            'capability_type' => 'post', 'map_meta_cap' => true, 'rewrite' => false, 'query_var' => false,
        ) );
    }

    public static function register_post_type() {
        self::register_inquiry_type( self::CPT, 'TOYYIE Next 询盘', true );
        self::register_inquiry_type( self::TEST_CPT, 'TOYYIE Next R1 测试询盘', 'edit.php?post_type=' . self::CPT );
    }

'''
    text = text[:start] + register + text[end:]
    old_columns = "        add_filter( 'manage_' . self::CPT . '_posts_columns', array( __CLASS__, 'admin_columns' ) );\n        add_action( 'manage_' . self::CPT . '_posts_custom_column', array( __CLASS__, 'admin_column_content' ), 10, 2 );"
    new_columns = "        foreach ( array( self::CPT, self::TEST_CPT ) as $inquiry_type ) {\n            add_filter( 'manage_' . $inquiry_type . '_posts_columns', array( __CLASS__, 'admin_columns' ) );\n            add_action( 'manage_' . $inquiry_type . '_posts_custom_column', array( __CLASS__, 'admin_column_content' ), 10, 2 );\n        }"
    text = need(text, old_columns, new_columns, "both inquiry admin columns")
    text = need(text, "        Toyyie_Squishy_Planner_NextGen_Data::activate();",
                "        Toyyie_SQPN_NextGen_Migration::maybe_migrate();\n        Toyyie_Squishy_Planner_NextGen_Data::activate();", "activation migration")
    text = need(text, "'post_type' => self::CPT,", "'post_type' => self::active_cpt(),", "test CPT submission")
    owner = "        update_post_meta( $post_id, '_toyyie_sqpn_next_sales_owner', 'Ivan Ou' );"
    test_branch = owner + r'''
        if ( self::TEST_MODE ) {
            update_post_meta( $post_id, '_toyyie_sqpn_next_test_mode', 1 );
            update_post_meta( $post_id, '_toyyie_sqpn_next_mail_status', 'suppressed_test_mode' );
            update_post_meta( $post_id, '_toyyie_sqpn_next_customer_mail_status', 'suppressed_test_mode' );
            self::respond_submission_success( $redirect, $post_id, false, $data );
        }'''
    text = need(text, owner, test_branch, "test-only inquiry branch")
    marker = "    public static function process_queued_emails( $post_id ) {\n"
    text = need(text, marker, marker + "        if ( self::TEST_MODE ) { return; }\n", "suppress cron emails")
    text = text.replace("self::CPT !== get_post_type( $post_id )", "self::active_cpt() !== get_post_type( $post_id )")
    text = text.replace("self::CPT !== get_post_type($post_id)", "self::active_cpt() !== get_post_type($post_id)")
    text = text.replace("add_meta_box( 'toyyie-sqpn-nextgen-details', '捏捏乐规划器询盘详情', array( __CLASS__, 'render_meta_box' ), self::CPT, 'normal', 'high' );",
        "add_meta_box( 'toyyie-sqpn-nextgen-details', '捏捏乐规划器询盘详情', array( __CLASS__, 'render_meta_box' ), self::CPT, 'normal', 'high' );\n        add_meta_box( 'toyyie-sqpn-nextgen-test-details', 'R1 TEST 询盘详情（不发送邮件）', array( __CLASS__, 'render_meta_box' ), self::TEST_CPT, 'normal', 'high' );")
    text = need(text, "$subdir = '/toyyie-squishy-planner-nextgen-inquiries/' . gmdate( 'Y/m' );",
        "$folder = self::TEST_MODE ? 'toyyie-squishy-planner-nextgen-test-inquiries' : 'toyyie-squishy-planner-nextgen-inquiries';\n        $subdir = '/' . $folder . '/' . gmdate( 'Y/m' );", "test upload dir")
    text = need(text, "$directory = trailingslashit( $uploads['basedir'] ) . 'toyyie-squishy-planner-nextgen-inquiries/' . gmdate( 'Y/m' );",
        "$folder = self::TEST_MODE ? 'toyyie-squishy-planner-nextgen-test-inquiries' : 'toyyie-squishy-planner-nextgen-inquiries';\n        $directory = trailingslashit( $uploads['basedir'] ) . $folder . '/' . gmdate( 'Y/m' );", "test safeupload dir")
    text = need(text, "if ( ! $post_id || ! current_user_can( 'edit_post', $post_id ) ) { wp_die( 'Not allowed.', 403 ); }",
        "if ( ! $post_id || self::active_cpt() !== get_post_type( $post_id ) || ! current_user_can( 'edit_post', $post_id ) ) { wp_die( 'Not allowed.', 403 ); }", "download CPT authorization")
    safe_helper = r'''    private static function safe_upload_path( $file_path ) {
        if ( ! is_string( $file_path ) || '' === $file_path ) { return false; }
        $uploads = wp_upload_dir();
        $folder = self::TEST_MODE ? 'toyyie-squishy-planner-nextgen-test-inquiries' : 'toyyie-squishy-planner-nextgen-inquiries';
        $root = realpath( trailingslashit( $uploads['basedir'] ) . $folder );
        $path = realpath( $file_path );
        if ( false === $root || false === $path || ! is_file( $path ) || ! is_readable( $path ) ) { return false; }
        return 0 === strpos( wp_normalize_path( $path ), trailingslashit( wp_normalize_path( $root ) ) ) ? $path : false;
    }

'''
    download_marker = "    public static function download_file() {"
    text = need(text, download_marker, safe_helper + download_marker, "safe download helper")
    old_download = """        $files = get_post_meta( $post_id, '_toyyie_sqpn_next_files', true );
        if ( empty( $files[ $field ]['path'] ) || ! is_readable( $files[ $field ]['path'] ) ) { wp_die( 'File not found.', 404 ); }
        $file = $files[ $field ];
        nocache_headers();
        header( 'Content-Type: application/octet-stream' );
        header( 'Content-Disposition: attachment; filename="' . rawurlencode( $file['original_name'] ) . '"' );
        header( 'Content-Length: ' . filesize( $file['path'] ) );
        readfile( $file['path'] ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_system_read_readfile
        exit;"""
    new_download = """        $files = get_post_meta( $post_id, '_toyyie_sqpn_next_files', true );
        $file = is_array( $files ) ? ( $files[ $field ] ?? null ) : null;
        $path = is_array( $file ) ? self::safe_upload_path( $file['path'] ?? '' ) : false;
        if ( ! $path || empty( $file['original_name'] ) ) { wp_die( 'File not found.', '', array( 'response' => 404 ) ); }
        $filename = sanitize_file_name( $file['original_name'] );
        if ( '' === $filename ) { $filename = 'download'; }
        nocache_headers();
        header( 'X-Content-Type-Options: nosniff' );
        header( 'Content-Type: application/octet-stream' );
        header( "Content-Disposition: attachment; filename*=UTF-8''" . rawurlencode( $filename ) );
        header( 'Content-Length: ' . filesize( $path ) );
        readfile( $path ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_system_read_readfile
        exit;"""
    text = need(text, old_download, new_download, "safe attachment download")

    return text

def transform_data(text: str) -> str:
    text = need(text, "const VERSION = '2.6.6';", f"const VERSION = '{VERSION}';", "data version")
    text = need(text, "    private static $frontend_config = null;",
        "    private static $frontend_config = null;\n    private static $migration_blocked = false;", "migration state flag")
    text = need(text, "public static function activate() { self::seed_defaults(); }",
        "public static function activate() { $state = Toyyie_SQPN_NextGen_Migration::maybe_migrate(); if ( in_array( $state['status'] ?? '', array( 'complete', 'no_legacy_source' ), true ) ) { self::seed_defaults(); } else { self::$migration_blocked = true; } }", "data activate migration")
    text = need(text, "    public static function localize_frontend() {\n",
        "    public static function localize_frontend() {\n        $migration_state = Toyyie_SQPN_NextGen_Migration::maybe_migrate();\n        if ( ! in_array( $migration_state['status'] ?? '', array( 'complete', 'no_legacy_source' ), true ) ) { self::$migration_blocked = true; self::$frontend_config = array( 'products' => array(), 'test_mode' => true, 'migration_error' => true ); return; }\n", "frontend migration gate")
    text = need(text, "    public static function get_products() {\n",
        "    public static function get_products() {\n        if ( self::$migration_blocked ) { return array(); }\n", "block fake product defaults")
    text = need(text, "'default_moq' => 100,", "'default_moq' => 100,\n            'test_mode' => defined( 'TOYYIE_SQPN_NEXTGEN_TEST_MODE' ) && TOYYIE_SQPN_NEXTGEN_TEST_MODE,", "test mode config")
    return text

def transform_template(text: str) -> str:
    text = need(text, "$success_mail_triggered = ! empty( $success_payload['customer_confirmation_triggered'] );",
        "$is_test_mode = defined( 'TOYYIE_SQPN_NEXTGEN_TEST_MODE' ) && TOYYIE_SQPN_NEXTGEN_TEST_MODE;\n$success_mail_triggered = ! empty( $success_payload['customer_confirmation_triggered'] );", "template test flag")
    marker = "$success_country_value = ! empty( $success_payload['country'] ) ? (string) $success_payload['country'] : 'As selected in your planner';"
    return need(text, marker, marker + r'''
if ( $is_test_mode ) {
    $success_message = 'This was a TEST submission. The record was saved separately; no customer email was sent.';
    $success_mail_note = 'TEST MODE: no customer email, sales notification or advertising conversion was triggered.';
    $success_mail_status = 'TEST MODE · NO EMAIL';
    $success_inbox_kicker = 'TEST SUBMISSION SAVED';
    $success_inbox_title = 'R1 acceptance test complete.';
    $success_inbox_copy = 'This test record is isolated from live customer inquiries.';
    $success_email_label = 'TEST CONTACT';
}
''', "test success copy")

def transform_js(text: str) -> str:
    text = need(text, "    var config = configResult.config || {};", "    var config = configResult.config || {};\n    var isTestMode = config.test_mode === true;", "JS test flag")
    text = need(text, "    function triggerVirtualThankYou(redirectUrl) {\n", "    function triggerVirtualThankYou(redirectUrl) {\n      if (isTestMode) return;\n", "disable test conversions")
    patterns = [
        (r"      if \(successMessage\) \{\n.*?\n      \}", "      if (successMessage) successMessage.textContent = isTestMode ? 'This was a TEST submission. The record was saved separately; no customer email was sent.' : (currentMailTriggered ? 'We\\'ve sent your selected products and order details to your inbox. Here\\'s a preview of the message to look for.' : 'Your inquiry has been saved. Ivan from our Sales Team will be in touch within 12 hours.');"),
        (r"      if \(successMailNote\) \{\n.*?\n      \}", "      if (successMailNote) successMailNote.textContent = isTestMode ? 'TEST MODE: no customer email, sales notification or advertising conversion was triggered.' : (currentMailTriggered ? 'If you don\\'t see our email, check your Spam, Junk or Promotions folder.' : 'Your inquiry is safely saved. Ivan Ou from our Sales Team will contact you within 12 hours.');"),
        (r"      if \(successMailStatus\).*?;", "      if (successMailStatus) successMailStatus.textContent = isTestMode ? 'TEST MODE · NO EMAIL' : (currentMailTriggered ? 'EMAIL ON ITS WAY' : 'IVAN WILL FOLLOW UP');"),
        (r"      if \(successInboxKicker\).*?;", "      if (successInboxKicker) successInboxKicker.textContent = isTestMode ? 'TEST SUBMISSION SAVED' : (currentMailTriggered ? 'A NOTE IS WAITING FOR YOU' : 'YOUR REQUEST IS WITH OUR TEAM');"),
        (r"      if \(successInboxTitle\).*?;", "      if (successInboxTitle) successInboxTitle.textContent = isTestMode ? 'R1 acceptance test complete.' : (currentMailTriggered ? 'Take a look in your inbox.' : 'Ivan will be in touch soon.');"),
        (r"      if \(successInboxCopy\).*?;", "      if (successInboxCopy) successInboxCopy.textContent = isTestMode ? 'This test record is isolated from live customer inquiries.' : (currentMailTriggered ? 'Your TOYYIE order summary is on its way to your inbox. Open your email and find the message below.' : 'Your inquiry is safely saved. Ivan will follow up with you by email within 12 hours.');"),
        (r"      if \(successEmailLabel\).*?;", "      if (successEmailLabel) successEmailLabel.textContent = isTestMode ? 'TEST CONTACT' : (currentMailTriggered ? 'SENT TO' : 'CONTACT EMAIL');"),
    ]
    for pattern, replacement in patterns:
        text, count = re.subn(pattern, replacement, text, count=1, flags=re.S)
        if count != 1: raise RuntimeError(f"JS test-mode patch did not match: {pattern}")
    text = need(text,
        "        quoteCount.textContent = 'Inquiry Received';\n        quoteMoq.textContent = currentInquiryReference ? ('Reference #' + currentInquiryReference + (currentMailTriggered ? ' · Confirmation email requested' : ' · TOYYIE will follow up')) : 'Your quote request has been saved';\n        flowAction.textContent = 'Submitted ✓';",
        "        quoteCount.textContent = isTestMode ? 'Test Submission Complete' : 'Inquiry Received';\n        quoteMoq.textContent = isTestMode ? 'TEST mode: saved separately; no email or conversion.' : (currentInquiryReference ? ('Reference #' + currentInquiryReference + (currentMailTriggered ? ' · Confirmation email requested' : ' · TOYYIE will follow up')) : 'Your quote request has been saved');\n        flowAction.textContent = isTestMode ? 'Test Complete ✓' : 'Submitted ✓';",
        "test quote bar")
    return text

def build(source_zip: Path, output_dir: Path) -> Path:
    if not source_zip.is_file(): raise FileNotFoundError(source_zip)
    if output_dir.exists(): shutil.rmtree(output_dir)
    root = output_dir / PLUGIN_DIR
    root.mkdir(parents=True)
    with zipfile.ZipFile(source_zip) as archive:
        bad = archive.testzip()
        if bad: raise RuntimeError(f"Corrupt source archive member: {bad}")
        members = [n for n in archive.namelist() if n.startswith(SOURCE_PREFIX) and not n.endswith("/")]
        if not members: raise RuntimeError(f"Missing source folder {SOURCE_PREFIX}")
        for name in members:
            relative = name[len(SOURCE_PREFIX):]
            if not relative or relative.startswith("../"): raise RuntimeError(f"Unsafe path: {name}")
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            raw = archive.read(name)
            if target.suffix.lower() in {".php", ".js", ".css", ".txt", ".md"}:
                try: text = raw.decode("utf-8")
                except UnicodeDecodeError: target.write_bytes(raw); continue
                # Order matters: replace the shorter class name before the longer Data_Next class.
                replacements = [
                    ("Toyyie_Squishy_Planner_Next", "Toyyie_Squishy_Planner_NextGen"),
                    ("Toyyie_Squishy_Planner_Data_Next", "Toyyie_Squishy_Planner_NextGen_Data"),
                    ("Toyyie_SQPN_Legacy_Inquiries", "Toyyie_SQPN_NextGen_Legacy_Inquiries"),
                    ("Toyyie_SQPN_Hero_Facts", "Toyyie_SQPN_NextGen_Hero_Facts"),
                    ("TOYYIE_SQPN_URL", "TOYYIE_SQPN_NEXTGEN_URL"),
                    ("window.TOYYIE_SQPN_CONFIG", "window.TOYYIE_SQPN_NEXTGEN_CONFIG"),
                    ("toyyie_sqpn", "toyyie_sqpn_next"),
                    ("sqpn_success", "toyyie_sqpn_next_success"),
                    ("data-toyyie-squishy-catalog", "data-toyyie-squishy-catalog-nextgen"),
                    ("data-sqpn-", "data-sqpn-nextgen-"),
                    ("toyyie-squishy-planner-next", "toyyie-squishy-planner-nextgen"),
                    ("toyyie-squishy-planner-", "toyyie-squishy-planner-nextgen-"),
                    ("toyyie_squishy_planner", "toyyie_squishy_planner_next"),
                    ("toyyie-sqpn-", "toyyie-sqpn-nextgen-"),
                    ("toyyie:sqpn-", "toyyie:sqpn-nextgen-"),
                ]
                for old, new in replacements: text = text.replace(old, new)
                if relative == "toyyie-squishy-planner-next.php": text = transform_main(text)
                elif relative == "includes/class-toyyie-squishy-planner-data-next.php": text = transform_data(text)
                elif relative == "templates/squishy-catalog.php": text = transform_template(text)
                elif relative == "assets/js/squishy-catalog-2.6.5.js": text = transform_js(text)
                target.write_text(text, encoding="utf-8")
            else:
                target.write_bytes(raw)

    # The legacy source file name was transformed with the NextGen prefix in its path.
    # Rename source files whose require paths were namespace-prefixed in the text pass.
    for old_name, new_name in (
        ("class-toyyie-sqpn-hero-facts.php", "class-toyyie-sqpn-nextgen-hero-facts.php"),
    ):
        old_path = root / "includes" / old_name
        new_path = root / "includes" / new_name
        if old_path.exists(): old_path.rename(new_path)
    unused_legacy_migrator = root / "includes/class-toyyie-sqpn-legacy-inquiries.php"
    if unused_legacy_migrator.exists(): unused_legacy_migrator.unlink()

    (root / "includes/class-toyyie-sqpn-nextgen-migration.php").write_text(migration_php(), encoding="utf-8")
    (root / "includes/class-toyyie-sqpn-nextgen-legacy-history.php").write_text(legacy_history_php(), encoding="utf-8")

    old_main = root / "toyyie-squishy-planner-next.php"
    main = root / "toyyie-squishy-planner-nextgen.php"
    if old_main.exists(): old_main.rename(main)
    if not main.exists(): raise RuntimeError("New plugin main file missing")
    main_text = main.read_text(encoding="utf-8")
    if "Toyyie_SQPN_NextGen_Legacy_History::init();" not in main_text:
        raise RuntimeError("Legacy history integration missing from main file")

    install = root / "INSTALLATION.txt"
    if install.exists():
        t = install.read_text(encoding="utf-8")
        t = t.replace("Upload as an update to the existing plugin", "Install as a second plugin; keep the legacy plugin active during R1 acceptance")
        t = t.replace("update the existing TOYYIE Squishy Planner plugin", "install TOYYIE Squishy Planner Next as a second plugin; do not overwrite the legacy plugin")
        install.write_text(t, encoding="utf-8")

    # Strip inherited research/install notes from the runtime package; keep only accurate Next R1 docs.
    for stale in ("SEO-IMPLEMENTATION-NOTES.txt", "SEOPRESS-FINAL-URL-SETUP.txt", "SHIPPING-DATA-SOURCES.md"):
        candidate = root / stale
        if candidate.exists(): candidate.unlink()
    unused_og = root / "assets/images/seo/og-ready-mold-squishy-1200x630.webp"
    if unused_og.exists(): unused_og.unlink()

    (root / "readme.txt").write_text(
        "TOYYIE Squishy Planner Next — R1 acceptance build\\n\\n"
        "=== TOYYIE Squishy Planner Next ===\\n"
        "Contributors: toyyie\\n"
        "Requires at least: 6.0\\n"
        "Requires PHP: 7.4\\n"
        f"Stable tag: {VERSION}\\n\\n"
        "Independent second plugin for R1 acceptance. It does not overwrite the legacy TOYYIE Squishy Planner.\\n\\n"
        "Shortcode: [toyyie_squishy_planner_next]\\n\\n"
        "R1 includes the two responsive branding hero sections, dynamic Standard/PU 100-piece starting prices, MOQ and packaging facts, and quantity-tier production windows. This acceptance build runs server-side TEST mode: test submissions are stored in a separate TEST inquiry type and upload directory; no customer email, internal sales email or advertising conversion is triggered.\\n\\n"
        "Legacy settings are copied once into NextGen-prefixed options during activation. Existing legacy options and inquiry records are not changed. Keep the old plugin active until all R1-R4 and final regression tests pass.\\n",
        encoding="utf-8"
    )
    (root / "INSTALLATION.txt").write_text(
        "TOYYIE Squishy Planner Next — R1 acceptance installation\\n\\n"
        "1. Back up the WordPress database and wp-content/uploads before testing.\\n"
        "2. Upload this ZIP as a NEW plugin. Do not use Replace Current with the legacy plugin.\\n"
        "3. Activate TOYYIE Squishy Planner Next. WordPress should show it as a second plugin entry beside the legacy plugin.\\n"
        "4. Create a hidden/noindex test page and insert [toyyie_squishy_planner_next]. Do not change the live advertising page yet.\\n"
        "5. Verify the two hero images, responsive device images, live Standard/PU starting prices, MOQ, packaging facts, production windows, catalog and Steps 1-4.\\n"
        "6. If you submit a test inquiry, it is stored under the Next R1 TEST inquiry menu and its artwork goes to the NextGen TEST upload folder. No customer or sales email and no conversion event are sent.\\n"
        "7. Keep the legacy plugin active. Do not switch the live shortcode or delete the old plugin until R1-R4 and P5 are accepted.\\n",
        encoding="utf-8"
    )

    build_info = {
        "plugin": "TOYYIE Squishy Planner Next",
        "slug": PLUGIN_DIR,
        "version": VERSION,
        "shortcode": "toyyie_squishy_planner_next",
        "source_handoff_sha256": sha256(source_zip.read_bytes()),
        "test_mode": True,
        "scope": "R1 only",
    }
    (root / "build-info.json").write_text(json.dumps(build_info, indent=2), encoding="utf-8")

    manifest = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix.lower() in {".webp", ".png", ".jpg", ".jpeg"}:
            rel = p.relative_to(root).as_posix()
            manifest[rel] = {"bytes": p.stat().st_size, "sha256": sha256(p.read_bytes())}
    (root / "assets-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (root / "NEXTGEN-R1-TEST-NOTES.md").write_text(
        "# TOYYIE Squishy Planner Next — R1 acceptance build\n\n"
        f"Version: {VERSION}\n\n"
        "Plugin directory: toyyie-squishy-planner-nextgen.\n"
        "Shortcode: [toyyie_squishy_planner_next].\n\n"
        "This R1 build runs in server-side TEST mode: inquiry records use a separate TEST CPT and upload directory; customer/internal email and advertising conversion are suppressed.\n\n"
        "On activation, legacy product, workflow, packaging, logistics and home-image options are copied once into NextGen-prefixed options. The old options are never written.\n\n"
        "R1 scope only: responsive hero imagery, dynamic Standard/PU 100-piece starting prices, MOQ/packaging facts and quantity-tier production windows. R2-R4 are not part of this R1 test package.\n\n"
        "Keep the legacy plugin active during R1 acceptance. Do not delete it until R1-R4 and final regression pass.\n",
        encoding="utf-8"
    )
    return root

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-zip", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    root = build(args.source_zip, args.output_dir)
    print(f"Built {root}")
    print(f"Files: {sum(1 for p in root.rglob('*') if p.is_file())}")
    print(f"Bytes: {sum(p.stat().st_size for p in root.rglob('*') if p.is_file())}")

if __name__ == "__main__":
    main()
