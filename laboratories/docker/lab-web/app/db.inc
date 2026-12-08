<?php
// Shared DB connection for the Experiment Registry (password installed at lab up; never logged).
function lab_db(): mysqli {
    mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
    $pw = trim((string) file_get_contents('/run/lab/db_app_password'));
    $db = new mysqli('db', 'registry', $pw, 'registry', 3306);
    $db->set_charset('utf8mb4');
    return $db;
}
function lab_json(int $code, array $data): void {
    http_response_code($code);
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode($data, JSON_UNESCAPED_SLASHES);
}
