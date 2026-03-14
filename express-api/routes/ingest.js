const fs = require('fs');
const FormData = require('form-data');
const axios = require('axios');
const Document = require('../models/Document');
const ContentChunk = require('../models/ContentChunk');

const PYTHON_SERVICE_URL = process.env.PYTHON_SERVICE_URL || 'http://localhost:8000';

module.exports = async (req, res) => {
    try {
        if (!req.file) {
            return res.status(400).json({ error: 'No file provided.' });
        }

        const formData = new FormData();
        formData.append('file', fs.createReadStream(req.file.path), {
            filename: req.file.originalname,
            contentType: req.file.mimetype
        });

        const pythonResponse = await axios.post(`${PYTHON_SERVICE_URL}/extract`, formData, {
            headers: formData.getHeaders()
        });

        const chunks = pythonResponse.data.chunks;
        if (!chunks || chunks.length === 0) {
            return res.status(400).json({ error: 'No text could be extracted.' });
        }

        // 3. Cleanup: If a document with this filename exists, delete its chunks and questions
        const existingDoc = await Document.findOne({ filename: req.file.originalname });
        if (existingDoc) {
            const oldChunks = await ContentChunk.find({ documentId: existingDoc._id }, '_id');
            const oldChunkIds = oldChunks.map(c => c._id);
            await Question.deleteMany({ sourceChunkId: { $in: oldChunkIds } });
            await ContentChunk.deleteMany({ documentId: existingDoc._id });
            await Document.deleteOne({ _id: existingDoc._id });
        }

        const doc = new Document({
            filename: req.file.originalname,
            subject: req.body.subject || 'General',
            grade: req.body.grade || 1,
        });
        await doc.save();

        const chunkDocs = chunks.map((text, index) => ({
            documentId: doc._id,
            topic: req.body.topic || doc.subject,
            textContent: text,
            chunkIndex: index
        }));

        await ContentChunk.insertMany(chunkDocs);

        fs.unlinkSync(req.file.path);

        res.status(200).json({
            message: 'Ingestion successful.',
            documentId: doc._id,
            chunksProcessed: chunks.length
        });
    } catch (error) {
        console.error('Extraction Error:', error.response?.data || error.message);
        
        if (req.file && fs.existsSync(req.file.path)) {
            fs.unlinkSync(req.file.path);
        }

        res.status(500).json({ error: 'Internal server error during ingestion.' });
    }
};
