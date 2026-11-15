/**
 * Dynamic Course Catalog Manager
 * Persists and synchronizes uploaded lecture transcripts across Student, Instructor, and Admin views.
 */

export const DEFAULT_COURSES = [
  {
    id: "genai_bootcamp_2026",
    title: "GenAI Bootcamp 2026",
    videos: [
      {
        id: "yt_rag_course_101",
        title: "Building a YouTube RAG Chatbot with FastAPI",
        duration: "18:42",
        desc: "Learn how to build a complete RAG system with FastAPI, LangChain, Pinecone, and Google Gemini."
      },
      {
        id: "yt_rag_course_102",
        title: "Chunking Strategies and Vector Embeddings Explained",
        duration: "24:15",
        desc: "Deep dive into recursive character splitting, sliding windows, and semantic embedding generation."
      }
    ]
  },
  {
    id: "python_course",
    title: "Python Mastery 2026",
    videos: [
      {
        id: "py_001",
        title: "Python Decorators & Closures",
        duration: "15:20",
        desc: "Master first-class functions, lexical closures, decorator factories, and functools.wraps."
      },
      {
        id: "py_002",
        title: "Asyncio & Concurrency in Modern Python",
        duration: "21:05",
        desc: "Understand coroutines, event loops, tasks, gather, and non-blocking I/O in Python 3.11+."
      }
    ]
  }
];

const STORAGE_KEY = "edup_course_catalog";

function safeGet(key) {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      return window.localStorage.getItem(key);
    }
    if (typeof globalThis !== "undefined" && globalThis.localStorage) {
      return globalThis.localStorage.getItem(key);
    }
  } catch {}
  return null;
}

function safeSet(key, value) {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      window.localStorage.setItem(key, value);
    } else if (typeof globalThis !== "undefined" && globalThis.localStorage) {
      globalThis.localStorage.setItem(key, value);
    }
  } catch (err) {
    console.error("[Catalog] Failed to persist catalog:", err);
  }
}

export function getCourseCatalog() {
  const raw = safeGet(STORAGE_KEY);
  if (raw) {
    try {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed) && parsed.length > 0) {
        return parsed;
      }
    } catch {}
  }
  return JSON.parse(JSON.stringify(DEFAULT_COURSES));
}

export function saveCourseCatalog(catalog) {
  safeSet(STORAGE_KEY, JSON.stringify(catalog));
}

export function addOrUpdateVideoInCatalog({ courseId, videoId, videoTitle, desc = "" }) {
  const catalog = getCourseCatalog();
  const cId = (courseId || "").trim();
  const vId = (videoId || "").trim();
  const vTitle = (videoTitle || "").trim() || vId.replace(/_/g, " ");

  let course = catalog.find((c) => c.id === cId);
  if (!course) {
    // Generate clean human-readable title from ID (e.g. "cloud_computing" -> "Cloud Computing")
    const cleanTitle = cId
      .replace(/[_-]/g, " ")
      .replace(/\b\w/g, (char) => char.toUpperCase());

    course = {
      id: cId,
      title: cleanTitle,
      videos: []
    };
    catalog.push(course);
  }

  let video = course.videos.find((v) => v.id === vId);
  if (!video) {
    video = {
      id: vId,
      title: vTitle,
      duration: "15:00",
      desc: desc || "New lecture transcript uploaded by Instructor."
    };
    course.videos.push(video);
  } else {
    video.title = vTitle;
    if (desc) video.desc = desc;
  }

  saveCourseCatalog(catalog);
  return catalog;
}

export function removeVideoFromCatalog({ courseId, videoId }) {
  const catalog = getCourseCatalog();
  const cId = (courseId || "").trim();
  const vId = (videoId || "").trim();

  const course = catalog.find((c) => c.id === cId);
  if (course) {
    course.videos = course.videos.filter((v) => v.id !== vId);
    saveCourseCatalog(catalog);
  }
  return catalog;
}

export function removeCourseFromCatalog(courseId) {
  let catalog = getCourseCatalog();
  const cId = (courseId || "").trim();
  catalog = catalog.filter((c) => c.id !== cId);
  saveCourseCatalog(catalog);
  return catalog;
}
