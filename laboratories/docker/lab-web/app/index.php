<?php
// LinuxForge lab landing page (EXP-034): fixed body plus the request scheme.
header('Content-Type: text/plain; charset=utf-8');
$scheme = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off') ? 'https' : 'http';
echo "LinuxForge lab web server OK\n";
echo "scheme=" . $scheme . "\n";
echo "server=web.lab.linuxforge.test\n";
