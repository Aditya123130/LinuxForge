<?php
// LinuxForge Experiment Registry (SVC-09): list/filter experiments, register and query runs.
// Every input is validated against a strict pattern and every query is a prepared statement.
require __DIR__ . '/db.inc';
try {
    $db = lab_db();
    $method = $_SERVER['REQUEST_METHOD'];
    if ($method === 'GET' && isset($_GET['runs'])) {
        $exp = (string) $_GET['runs'];
        if (!preg_match('/^EXP-[0-9]{3}$/', $exp)) { lab_json(400, ['error' => 'invalid experiment id']); exit; }
        $st = $db->prepare('SELECT run_id, experiment_id, status FROM runs WHERE experiment_id = ? ORDER BY run_id');
        $st->bind_param('s', $exp);
        $st->execute();
        $rows = $st->get_result()->fetch_all(MYSQLI_ASSOC);
        lab_json(200, ['runs' => $rows, 'count' => count($rows)]);
    } elseif ($method === 'GET') {
        $cat = isset($_GET['category']) ? (string) $_GET['category'] : '';
        if ($cat !== '' && !preg_match('/^[a-z]{2,20}$/', $cat)) { lab_json(400, ['error' => 'invalid category']); exit; }
        if ($cat === '') {
            $st = $db->prepare('SELECT id, name, category, env_class FROM experiments ORDER BY id');
        } else {
            $st = $db->prepare('SELECT id, name, category, env_class FROM experiments WHERE category = ? ORDER BY id');
            $st->bind_param('s', $cat);
        }
        $st->execute();
        $rows = $st->get_result()->fetch_all(MYSQLI_ASSOC);
        $ver = $db->query('SELECT VERSION() AS v')->fetch_assoc()['v'];
        lab_json(200, ['experiments' => $rows, 'count' => count($rows), 'database' => 'mariadb ' . $ver]);
    } elseif ($method === 'POST') {
        $action = (string) ($_POST['action'] ?? '');
        $run = (string) ($_POST['run_id'] ?? '');
        if (!preg_match('/^lf-[a-z0-9-]{8,40}$/', $run)) { lab_json(400, ['error' => 'invalid run id']); exit; }
        if ($action === 'register') {
            $exp = (string) ($_POST['experiment_id'] ?? '');
            $status = (string) ($_POST['status'] ?? '');
            if (!preg_match('/^EXP-[0-9]{3}$/', $exp) || !in_array($status, ['PASS', 'FAIL', 'ERROR'], true)) {
                lab_json(400, ['error' => 'invalid registration']); exit;
            }
            $st = $db->prepare('INSERT INTO runs (run_id, experiment_id, status) VALUES (?, ?, ?)');
            $st->bind_param('sss', $run, $exp, $status);
            $st->execute();
            lab_json(201, ['registered' => $run]);
        } elseif ($action === 'delete') {
            $st = $db->prepare('DELETE FROM runs WHERE run_id = ?');
            $st->bind_param('s', $run);
            $st->execute();
            lab_json(200, ['deleted' => $st->affected_rows]);
        } else {
            lab_json(400, ['error' => 'unknown action']);
        }
    } else {
        lab_json(405, ['error' => 'method not allowed']);
    }
} catch (mysqli_sql_exception $e) {
    // Constraint violations are the client's error, not an outage (HRD-022); nothing internal is echoed.
    $code = $e->getCode();
    if ($code === 1062) {
        lab_json(409, ['error' => 'run id already registered']);
    } elseif ($code === 1452) {
        lab_json(400, ['error' => 'unknown experiment']);
    } else {
        lab_json(503, ['error' => 'database unavailable']);
    }
}
