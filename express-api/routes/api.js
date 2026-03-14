const express = require('express');
const router = express.Router();
const multer  = require('multer');
const upload = multer({ dest: 'uploads/' });

// Route placeholders
router.post('/ingest', upload.single('document'), require('./ingest'));
router.post('/generate-quiz', require('./generateQuiz'));
router.get('/quiz', require('./getQuiz'));
router.post('/submit-answer', require('./submitAnswer'));

module.exports = router;
